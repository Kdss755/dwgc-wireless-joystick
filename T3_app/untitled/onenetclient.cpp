#include "onenetclient.h"

#include <QNetworkAccessManager>
#include <QNetworkRequest>
#include <QNetworkReply>
#include <QUrlQuery>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <QJsonValue>
#include <QJsonParseError>
#include <QMessageAuthenticationCode>
#include <QCryptographicHash>
#include <QDebug>
#include <QStringList>
#include <utility>

namespace {

/** 云端 value 字段可能给数字，也可能给字符串（"30.5"），统一转 double */
double jsonToDouble(const QJsonValue &v)
{
    if (v.isDouble()) return v.toDouble();
    if (v.isBool())   return v.toBool() ? 1.0 : 0.0;
    const QString s = v.toString().trimmed();
    bool ok = false;
    const double d = s.toDouble(&ok);
    return ok ? d : 0.0;
}

/** true / "true" / 1 / "1" / "on" 都算开 */
bool jsonToBool(const QJsonValue &v)
{
    if (v.isBool())   return v.toBool();
    if (v.isDouble()) return v.toDouble() != 0.0;
    const QString s = v.toString().trimmed().toLower();
    return (s == QStringLiteral("true") || s == QStringLiteral("1")
            || s == QStringLiteral("on")  || s == QStringLiteral("yes"));
}

/** 属性标识匹配：先精确，失败再按“包含 mainKey”兜底（容忍 temperature / temp 之类差异） */
bool idMatches(const QString &identifier, const QString &wanted, const QString &fuzzyKey)
{
    if (identifier.compare(wanted, Qt::CaseInsensitive) == 0)
        return true;
    if (!fuzzyKey.isEmpty() && identifier.contains(fuzzyKey, Qt::CaseInsensitive))
        return true;
    return false;
}

} // namespace

OneNetClient::OneNetClient(QObject *parent)
    : QObject(parent)
    , m_nam(new QNetworkAccessManager(this))
{
}

OneNetClient::~OneNetClient() = default;

void OneNetClient::setConfig(const OneNetConfig &cfg)
{
    m_cfg = cfg;
}

QString OneNetClient::apiBase() const
{
    QString base = m_cfg.baseUrl.trimmed();
    if (base.isEmpty())
        base = (m_cfg.mode == ApiMode::DataStream)
                   ? QStringLiteral("http://api.heclouds.com")
                   : QStringLiteral("https://iot-api.heclouds.com");
    // 旧版接口挂在 api.heclouds.com 上，若用户忘了改地址这里兜一下
    if (m_cfg.mode == ApiMode::DataStream && base.contains(QStringLiteral("iot-api")))
        base = QStringLiteral("http://api.heclouds.com");
    while (base.endsWith(QLatin1Char('/')))
        base.chop(1);
    return base;
}

/**
 * 生成 Authorization
 *  1) 设置页里直接粘贴了 token  —— 原样使用（最省事，注意 et 过期）
 *  2) 填的是 access_key      —— 按官方算法现场签名：
 *       StringForSignature = et + "\n" + method + "\n" + res + "\n" + version
 *       sign = base64( HMAC-SHA1( base64decode(accessKey), StringForSignature ) )
 */
QString OneNetClient::buildAuthorization(const QString &res) const
{
    const QString raw = m_cfg.rawToken.trimmed();
    if (!raw.isEmpty())
        return raw;

    const QString accessKey = m_cfg.accessKey.trimmed();
    if (accessKey.isEmpty())
        return QString();

    const QString version = QStringLiteral("2018-10-31");
    const QString method  = QStringLiteral("sha1");
    const QString et      = QString::number(QDateTime::currentSecsSinceEpoch() + 3600);
    const QString sfs     = et + QLatin1Char('\n') + method + QLatin1Char('\n')
                            + res + QLatin1Char('\n') + version;

    // accessKey 参与签名前要先 base64 解码
    const QByteArray key = QByteArray::fromBase64(accessKey.toUtf8());
    const QByteArray sign = QMessageAuthenticationCode::hash(
                                sfs.toUtf8(), key, QCryptographicHash::Sha1).toBase64();

    return QStringLiteral("version=%1&res=%2&et=%3&method=%4&sign=%5")
        .arg(version,
             QString::fromLatin1(QUrl::toPercentEncoding(res)),
             et,
             method,
             QString::fromLatin1(QUrl::toPercentEncoding(QString::fromLatin1(sign))));
}

QNetworkRequest OneNetClient::makeRequest(const QUrl &url, bool jsonBody) const
{
    QNetworkRequest req(url);
    if (m_cfg.mode == ApiMode::DataStream) {
        // 旧版：普通鉴权，api-key 直接放 header
        req.setRawHeader("api-key", m_cfg.apiKey.trimmed().toUtf8());
    } else {
        const QString auth = buildAuthorization(QStringLiteral("products/") + m_cfg.productId);
        if (!auth.isEmpty())
            req.setRawHeader("Authorization", auth.toUtf8());
    }
    if (jsonBody)
        req.setHeader(QNetworkRequest::ContentTypeHeader,
                      QStringLiteral("application/json; charset=utf-8"));
    req.setTransferTimeout(15000);                 // 15 秒没响应就中断，手机弱网常见
    req.setAttribute(QNetworkRequest::RedirectPolicyAttribute,
                     QNetworkRequest::NoLessSafeRedirectPolicy);
    return req;
}

void OneNetClient::attachHandler(QNetworkReply *reply, const QString &action,
                                 const std::function<void(const QJsonObject &)> &onOk,
                                 const std::function<void()> &onDone)
{
    connect(reply, &QNetworkReply::finished, this, [this, reply, action, onOk, onDone]() {
        const QByteArray raw    = reply->readAll();
        const QString    errStr = reply->errorString();
        const bool       netFail = (reply->error() != QNetworkReply::NoError);
        const int        http    = reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt();
        reply->deleteLater();

        if (--m_pending <= 0) {
            m_pending = 0;
            emit busyChanged(false);
        }
        if (onDone)
            onDone();          // 复位各自的「在途」标志，无论成败都执行

        if (netFail) {
            if (errStr.contains(QStringLiteral("canceled"), Qt::CaseInsensitive)) {
                emit errorOccurred(QStringLiteral("[%1] 请求超时，请检查网络").arg(action));
            } else {
                emit errorOccurred(QStringLiteral("[%1] 网络错误 %2：%3").arg(action).arg(http).arg(errStr));
            }
            return;
        }

        QJsonParseError pe;
        const QJsonDocument doc = QJsonDocument::fromJson(raw, &pe);
        if (pe.error != QJsonParseError::NoError || !doc.isObject()) {
            emit errorOccurred(QStringLiteral("[%1] 返回内容不是合法 JSON：%2")
                                   .arg(action, QString::fromUtf8(raw.left(240))));
            return;
        }

        const QJsonObject obj = doc.object();

        if (m_cfg.mode == ApiMode::DataStream) {
            const int errnoCode = obj.value(QStringLiteral("errno")).toInt(0);
            if (errnoCode != 0) {
                emit errorOccurred(QStringLiteral("[%1] errno=%2 %3")
                                       .arg(action)
                                       .arg(errnoCode)
                                       .arg(obj.value(QStringLiteral("error")).toString()));
                return;
            }
        } else {
            const int code = obj.value(QStringLiteral("code")).toInt(-1);
            if (code != 0) {
                emit errorOccurred(QStringLiteral("[%1] code=%2 %3")
                                       .arg(action)
                                       .arg(code)
                                       .arg(obj.value(QStringLiteral("msg")).toString()));
                return;
            }
        }

        onOk(obj);
    });
}

// ---------------------------------------------------------------- 查询

void OneNetClient::fetchReadings()
{
    if (m_fetchBusy)           // 上一次还没回来，直接跳过，避免请求堆积
        return;
    if (m_cfg.mode == ApiMode::DataStream)
        fetchDataStream();
    else
        fetchThingModel();
}

void OneNetClient::fetchThingModel()
{
    if (m_cfg.productId.trimmed().isEmpty() || m_cfg.deviceName.trimmed().isEmpty()) {
        emit errorOccurred(QStringLiteral("还没配置产品ID / 设备名，点右上角齿轮填一下"));
        return;
    }
    if (m_cfg.accessKey.trimmed().isEmpty() && m_cfg.rawToken.trimmed().isEmpty()) {
        emit errorOccurred(QStringLiteral("还没填 access_key，点右上角「设置」把 OneNET API 访问密钥粘进去"));
        return;
    }

    QUrl url(apiBase() + QStringLiteral("/thingmodel/query-device-property"));
    QUrlQuery q;
    q.addQueryItem(QStringLiteral("product_id"),  m_cfg.productId.trimmed());
    q.addQueryItem(QStringLiteral("device_name"), m_cfg.deviceName.trimmed());
    url.setQuery(q);

    m_fetchBusy = true;
    QNetworkReply *r = m_nam->get(makeRequest(url, false));
    ++m_pending;
    emit busyChanged(true);
    attachHandler(r, QStringLiteral("查询温湿度"),
                  [this](const QJsonObject &obj) { parseThingModel(obj); },
                  [this]() { m_fetchBusy = false; });
}

void OneNetClient::fetchDataStream()
{
    if (m_cfg.deviceId.trimmed().isEmpty()) {
        emit errorOccurred(QStringLiteral("旧版接口需要先填「设备ID」"));
        return;
    }
    if (m_cfg.apiKey.trimmed().isEmpty()) {
        emit errorOccurred(QStringLiteral("旧版接口需要先填「api-key」"));
        return;
    }

    QUrl url(apiBase() + QStringLiteral("/devices/") + m_cfg.deviceId.trimmed()
             + QStringLiteral("/datapoints"));
    QStringList dsIds;
    for (const QString &id : {m_cfg.tempId, m_cfg.humId, m_cfg.pitchId, m_cfg.rollId,
                              m_cfg.smokeId, m_cfg.flameId, m_cfg.powerId}) {
        const QString t = id.trimmed();
        if (!t.isEmpty() && !dsIds.contains(t))
            dsIds << t;
    }
    QUrlQuery q;
    q.addQueryItem(QStringLiteral("datastream_id"), dsIds.join(QLatin1Char(',')));
    q.addQueryItem(QStringLiteral("limit"), QStringLiteral("1"));
    q.addQueryItem(QStringLiteral("sort"),  QStringLiteral("DESC"));
    url.setQuery(q);

    m_fetchBusy = true;
    QNetworkReply *r = m_nam->get(makeRequest(url, false));
    ++m_pending;
    emit busyChanged(true);
    attachHandler(r, QStringLiteral("查询数据流"),
                  [this](const QJsonObject &obj) { parseDataStream(obj); },
                  [this]() { m_fetchBusy = false; });
}

/**
 * 查设备在线状态
 * 注意：这个跟温湿度是「两条链路」——
 *   温湿度接口返回的是平台缓存的最后一次属性值，设备离线也照样有数据
 *   只有这个接口的 status 才代表设备当前是否连着平台
 */
void OneNetClient::fetchDeviceStatus()
{
    if (m_statusBusy)
        return;

    if (m_cfg.mode == ApiMode::DataStream) {
        if (m_cfg.deviceId.trimmed().isEmpty() || m_cfg.apiKey.trimmed().isEmpty())
            return;

        QUrl url(apiBase() + QStringLiteral("/devices/") + m_cfg.deviceId.trimmed());
        m_statusBusy = true;
        QNetworkReply *r = m_nam->get(makeRequest(url, false));
        ++m_pending;
        emit busyChanged(true);
        attachHandler(r, QStringLiteral("查询设备状态"),
                      [this](const QJsonObject &obj) {
            const QJsonObject d = obj.value(QStringLiteral("data")).toObject();
            const bool online = d.value(QStringLiteral("online")).toBool(false);
            emit deviceStatusReady(online ? 1 : 0, QString());
        }, [this]() { m_statusBusy = false; });
        return;
    }

    if (m_cfg.productId.trimmed().isEmpty() || m_cfg.deviceName.trimmed().isEmpty())
        return;
    if (m_cfg.accessKey.trimmed().isEmpty() && m_cfg.rawToken.trimmed().isEmpty())
        return;

    QUrl url(apiBase() + QStringLiteral("/device/detail"));
    QUrlQuery q;
    q.addQueryItem(QStringLiteral("product_id"),  m_cfg.productId.trimmed());
    q.addQueryItem(QStringLiteral("device_name"), m_cfg.deviceName.trimmed());
    url.setQuery(q);

    m_statusBusy = true;
    QNetworkReply *r = m_nam->get(makeRequest(url, false));
    ++m_pending;
    emit busyChanged(true);
    attachHandler(r, QStringLiteral("查询设备状态"),
                  [this](const QJsonObject &obj) {
        const QJsonObject d = obj.value(QStringLiteral("data")).toObject();
        const int st = d.value(QStringLiteral("status")).toInt(-1);
        const QString last = d.value(QStringLiteral("last_time")).toString();
        emit deviceStatusReady(st, last);
    }, [this]() { m_statusBusy = false; });
}

void OneNetClient::parseThingModel(const QJsonObject &root)
{
    // 正常返回：data 是属性数组；个别版本包一层 data.list
    QJsonArray list;
    const QJsonValue dataVal = root.value(QStringLiteral("data"));
    if (dataVal.isArray())
        list = dataVal.toArray();
    else if (dataVal.isObject())
        list = dataVal.toObject().value(QStringLiteral("list")).toArray();

    OneNetReading rd;
    rd.valid     = true;
    rd.localTime = QDateTime::currentDateTime();

    bool gotTemp = false, gotHum = false;

    for (const QJsonValue &item : std::as_const(list)) {
        const QJsonObject o = item.toObject();
        const QString id = o.value(QStringLiteral("identifier")).toString();
        const QJsonValue val = o.value(QStringLiteral("value"));

        if (!gotTemp && idMatches(id, m_cfg.tempId, QStringLiteral("temp"))) {
            rd.temperature    = jsonToDouble(val);
            rd.hasTemperature = true;
            gotTemp = true;
        } else if (!gotHum && idMatches(id, m_cfg.humId, QStringLiteral("humi"))) {
            rd.humidity    = jsonToDouble(val);
            rd.hasHumidity = true;
            gotHum = true;
        } else if (idMatches(id, m_cfg.ledId, QString())) {
            rd.ledOn  = jsonToBool(val);
            rd.hasLed = true;
        } else if (idMatches(id, m_cfg.buzzerId, QString())) {
            rd.buzzerOn  = jsonToBool(val);
            rd.hasBuzzer = true;
        } else if (!m_cfg.pitchId.trimmed().isEmpty()
                   && id.compare(m_cfg.pitchId.trimmed(), Qt::CaseInsensitive) == 0) {
            rd.pitch    = jsonToDouble(val);
            rd.hasPitch = true;
        } else if (!m_cfg.rollId.trimmed().isEmpty()
                   && id.compare(m_cfg.rollId.trimmed(), Qt::CaseInsensitive) == 0) {
            rd.roll    = jsonToDouble(val);
            rd.hasRoll = true;
        } else if (!m_cfg.smokeId.trimmed().isEmpty()
                   && id.compare(m_cfg.smokeId.trimmed(), Qt::CaseInsensitive) == 0) {
            rd.smoke    = jsonToDouble(val);
            rd.hasSmoke = true;
        } else if (!m_cfg.flameId.trimmed().isEmpty()
                   && id.compare(m_cfg.flameId.trimmed(), Qt::CaseInsensitive) == 0) {
            rd.flame    = int(qRound(jsonToDouble(val)));
            rd.hasFlame = true;
        } else if (!m_cfg.powerId.trimmed().isEmpty()
                   && id.compare(m_cfg.powerId.trimmed(), Qt::CaseInsensitive) == 0) {
            rd.powerOn  = jsonToBool(val);
            rd.hasPower = true;
        }

        if (!rd.time.isValid()) {
            // 云端 time 可能是数字（1795059504969），也可能是字符串
            const QJsonValue tv = o.value(QStringLiteral("time"));
            bool ok = false;
            qint64 ms = 0;
            if (tv.isDouble()) {
                ms = qint64(tv.toDouble());
                ok = true;
            } else {
                ms = tv.toString().toLongLong(&ok);
            }
            if (ok && ms > 0)
                rd.time = QDateTime::fromMSecsSinceEpoch(ms);
        }
    }

    if (!rd.hasTemperature && !rd.hasHumidity
        && !rd.hasPitch && !rd.hasRoll && !rd.hasSmoke && !rd.hasFlame && !rd.hasPower) {
        emit errorOccurred(QStringLiteral("云端没有返回任何已知属性，检查功能点标识（当前：%1 / %2）")
                               .arg(m_cfg.tempId, m_cfg.humId));
        return;
    }
    emit readingsReady(rd);
}

void OneNetClient::parseDataStream(const QJsonObject &root)
{
    const QJsonObject data = root.value(QStringLiteral("data")).toObject();
    const QJsonArray streams = data.value(QStringLiteral("datastreams")).toArray();

    OneNetReading rd;
    rd.valid     = true;
    rd.localTime = QDateTime::currentDateTime();

    for (const QJsonValue &sv : streams) {
        const QJsonObject s = sv.toObject();
        const QString id = s.value(QStringLiteral("id")).toString();
        const QJsonArray pts = s.value(QStringLiteral("datapoints")).toArray();
        if (pts.isEmpty())
            continue;

        // sort=DESC，第一条就是最新值
        const QJsonObject p0 = pts.at(0).toObject();
        const double v = jsonToDouble(p0.value(QStringLiteral("value")));

        if (idMatches(id, m_cfg.tempId, QStringLiteral("temp"))) {
            rd.temperature    = v;
            rd.hasTemperature = true;
        } else if (idMatches(id, m_cfg.humId, QStringLiteral("humi"))) {
            rd.humidity    = v;
            rd.hasHumidity = true;
        } else if (id.compare(m_cfg.pitchId.trimmed(), Qt::CaseInsensitive) == 0) {
            rd.pitch    = v;
            rd.hasPitch = true;
        } else if (id.compare(m_cfg.rollId.trimmed(), Qt::CaseInsensitive) == 0) {
            rd.roll    = v;
            rd.hasRoll = true;
        } else if (id.compare(m_cfg.smokeId.trimmed(), Qt::CaseInsensitive) == 0) {
            rd.smoke    = v;
            rd.hasSmoke = true;
        } else if (id.compare(m_cfg.flameId.trimmed(), Qt::CaseInsensitive) == 0) {
            rd.flame    = int(qRound(v));
            rd.hasFlame = true;
        } else if (id.compare(m_cfg.powerId.trimmed(), Qt::CaseInsensitive) == 0) {
            rd.powerOn  = (v != 0.0);
            rd.hasPower = true;
        }

        if (!rd.time.isValid()) {
            rd.time = QDateTime::fromString(p0.value(QStringLiteral("at")).toString(),
                                            QStringLiteral("yyyy-MM-dd HH:mm:ss.zzz"));
        }
    }

    if (!rd.hasTemperature && !rd.hasHumidity
        && !rd.hasPitch && !rd.hasRoll && !rd.hasSmoke && !rd.hasFlame && !rd.hasPower) {
        emit errorOccurred(QStringLiteral("数据流里没有任何已知属性（当前配置：%1 / %2）")
                               .arg(m_cfg.tempId, m_cfg.humId));
        return;
    }
    emit readingsReady(rd);
}

// ---------------------------------------------------------------- 控制

void OneNetClient::setSwitch(const QString &identifier, bool on)
{
    if (identifier.trimmed().isEmpty()) {
        emit switchSent(identifier, false, QStringLiteral("功能点标识为空"));
        return;
    }

    if (m_cfg.mode == ApiMode::DataStream) {
        if (m_cfg.deviceId.trimmed().isEmpty()) {
            emit switchSent(identifier, false, QStringLiteral("旧版接口需要先填设备ID"));
            return;
        }
        QJsonObject payload;
        payload.insert(identifier, on ? 1 : 0);
        const QByteArray body = QJsonDocument(payload).toJson(QJsonDocument::Compact);

        QUrl url(apiBase() + QStringLiteral("/cmds"));
        QUrlQuery q;
        q.addQueryItem(QStringLiteral("device_id"), m_cfg.deviceId.trimmed());
        url.setQuery(q);

        QNetworkReply *r = m_nam->post(makeRequest(url, false), body);
        ++m_pending;
        emit busyChanged(true);
        attachHandler(r, QStringLiteral("下发 %1").arg(identifier),
                      [this, identifier](const QJsonObject &) {
            emit switchSent(identifier, true,
                            QStringLiteral("命令已提交（旧版接口不保证设备应答）"));
        });
        return;
    }

    writeProperty(identifier, on);
}

void OneNetClient::writeProperty(const QString &identifier, const QVariant &value)
{
    postSetProperty(identifier, value,
                    [this, identifier](bool ok, const QString &msg) {
        emit switchSent(identifier, ok, msg);
    });
}

void OneNetClient::postSetProperty(const QString &identifier, const QVariant &value,
                                   const std::function<void(bool, const QString &)> &onResult)
{
    if (m_cfg.productId.trimmed().isEmpty() || m_cfg.deviceName.trimmed().isEmpty()) {
        onResult(false, QStringLiteral("未配置产品ID / 设备名"));
        return;
    }

    QJsonObject params;
    params.insert(identifier, QJsonValue::fromVariant(value));
    QJsonObject body;
    body.insert(QStringLiteral("product_id"),  m_cfg.productId.trimmed());
    body.insert(QStringLiteral("device_name"), m_cfg.deviceName.trimmed());
    body.insert(QStringLiteral("params"),      params);

    QUrl url(apiBase() + QStringLiteral("/thingmodel/set-device-property"));
    QNetworkReply *r = m_nam->post(makeRequest(url, true),
                                   QJsonDocument(body).toJson(QJsonDocument::Compact));
    ++m_pending;
    emit busyChanged(true);

    attachHandler(r, QStringLiteral("下发属性 %1").arg(identifier),
                  [onResult, identifier](const QJsonObject &obj) {
        // data.code == 200 表示设备已经回复设置结果
        const QJsonObject d = obj.value(QStringLiteral("data")).toObject();
        const int     devCode = d.value(QStringLiteral("code")).toInt(200);
        const QString devMsg  = d.value(QStringLiteral("msg")).toString();
        const bool    ok = (devCode == 200);
        if (ok)
            onResult(true, QStringLiteral("%1 已下发并收到设备应答").arg(identifier));
        else
            onResult(false, QStringLiteral("设备返回 %1 %2").arg(devCode).arg(devMsg));
    });
}

void OneNetClient::sendCommand(const QString &text)
{
    const QString cmd = text.trimmed();
    if (cmd.isEmpty()) {
        emit commandSent(false, QStringLiteral("命令内容为空"));
        return;
    }

    if (m_cfg.mode == ApiMode::DataStream) {
        if (m_cfg.deviceId.trimmed().isEmpty()) {
            emit commandSent(false, QStringLiteral("旧版接口需要先填设备ID"));
            return;
        }
        QUrl url(apiBase() + QStringLiteral("/cmds"));
        QUrlQuery q;
        q.addQueryItem(QStringLiteral("device_id"), m_cfg.deviceId.trimmed());
        url.setQuery(q);

        QNetworkReply *r = m_nam->post(makeRequest(url, false), cmd.toUtf8());
        ++m_pending;
        emit busyChanged(true);
        attachHandler(r, QStringLiteral("发送命令"),
                      [this](const QJsonObject &) {
            emit commandSent(true, QStringLiteral("命令已下发"));
        });
        return;
    }

    // 新版：把命令写进 string 型属性（默认标识 cmd），STM32 侧解析执行
    postSetProperty(m_cfg.cmdId, cmd,
                    [this](bool ok, const QString &msg) {
        emit commandSent(ok, msg);
    });
}
