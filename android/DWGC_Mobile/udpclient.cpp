#include "udpclient.h"

#include <QCoreApplication>
#include <QHostAddress>
#include <QNetworkDatagram>
#include <QtEndian>
#include <QDateTime>
#include <QDebug>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QStandardPaths>
#include <QTextStream>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonParseError>
#include <QUrl>
#include <QUrlQuery>
#include <QHttpMultiPart>
#include <QHttpPart>
#include <algorithm>

static constexpr quint8 MAGIC_DATA = 0xA5;
static constexpr quint8 MAGIC_HB   = 0xA6;
static constexpr quint8 MAGIC_ACK  = 0xA7;
static constexpr quint8 MAGIC_REQ  = 0xA8;
static constexpr quint8 MAGIC_RSP  = 0xA9;
static constexpr quint8 MAGIC_CFG_REQ = 0xAB;
static constexpr quint8 MAGIC_CFG_RSP = 0xAC;
static constexpr int CFG_BLOB_BYTES = 92;

// 参数字段，与固件 handleParamReq() 的 switch 保持一致
enum Field : quint8 {
    F_DEADZONE = 1,
    F_MODE     = 2,
    F_RAIL     = 3,
    F_PROFILE  = 4,
    F_FWVER    = 6,
    F_CAL      = 10,   // v0.1.7：校准命令（1 清极值、2 一键校准、3 只重取中位）
    F_RAW_LX   = 11,   // v0.1.7：实时 raw mV
    F_RAW_LY   = 12,
    F_RAW_RX   = 13,
    F_RAW_RY   = 14,
    F_RAW_TRIG = 15,
};

UdpClient::UdpClient(QObject *parent)
    : QObject(parent)
{
    m_clock.start();
    connect(&m_sock, &QUdpSocket::readyRead, this, &UdpClient::onReadyRead);
    m_poll.setInterval(1000);
    connect(&m_poll, &QTimer::timeout, this, &UdpClient::onPoll);
    // v0.1.5：断链看门狗独立于 1 Hz 轮询；否则最坏要等 1.5 s 阈值 + 最多 1 s 轮询间隔才变红，
    // 无法满足测试手册「板子断电 → App 1.5 s 内变红」。阈值 1.3 s + 50 ms 检查间隔。
    m_watch.setInterval(50);
    connect(&m_watch, &QTimer::timeout, this, &UdpClient::onWatchdog);
    // 100 Hz 遥测如果逐帧通知 QML，手机会被绑定重算/动画拖到卡顿，输入事件和
    // 回包处理都被排队（实测 RTT 被抬到几百 ms 甚至秒级）。这里合并成最多 25 Hz。
    m_axesTimer.setSingleShot(true);
    m_axesTimer.setInterval(40);
    connect(&m_axesTimer, &QTimer::timeout, this, [this]() { emit axesChanged(); });

    // v0.1.7：校准引导期间每 250 ms 读一次 5 路 raw mV（只在校准面板打开时启用，避免影响普通 RTT 样本）
    m_rawPoll.setInterval(250);
    connect(&m_rawPoll, &QTimer::timeout, this, [this]() { refreshRaw(); });

    // v0.1.7：备份/恢复超时保护（UDP 丢包时不至于一直 busy）
    m_cfgTimer.setSingleShot(true);
    m_cfgTimer.setInterval(1800);
    connect(&m_cfgTimer, &QTimer::timeout, this, [this]() {
        if (m_cfgBusy)
            abortConfig(m_cfgMode == 1 ? "备份超时：设备未响应（需 v0.9.50 固件）"
                                       : "恢复超时：设备未响应（需 v0.9.50 固件）");
    });

    refreshFirmwareFiles();   // 初始化固件目录与列表（不打印日志）
}

UdpClient::~UdpClient()
{
    m_sock.close();
}

void UdpClient::logLine(const QString &s)
{
    const QString line = QDateTime::currentDateTime().toString("HH:mm:ss") + "  " + s;
    m_log.append(line);
    while (m_log.size() > 80)
        m_log.removeFirst();
    emit logChanged();
}

void UdpClient::setConnected(bool on, const QString &why)
{
    if (m_connected != on) {
        m_connected = on;
        qInfo().noquote() << "DWGC_STATE" << (on ? "GREEN" : "RED")
                          << QDateTime::currentMSecsSinceEpoch();
        emit stateChanged();
    }
    if (m_status != why) {
        m_status = why;
        emit stateChanged();
    }
}

void UdpClient::start(const QString &ip)
{
    stop();
    m_ip = ip.trimmed();
    if (m_ip.isEmpty()) {
        m_status = "请输入设备 IP";
        emit stateChanged();
        return;
    }

    // 默认像固件/手机端约定一样监听 4210；本机联调/自动化测试可用 DWGC_LOCAL_PORT 换临时端口，
    // 避免和同一台电脑上的模拟设备抢 4210（手机真机不设置该环境变量，行为不变）。
    const bool envPort = qEnvironmentVariableIsSet("DWGC_LOCAL_PORT");
    const quint16 localPort = envPort ? quint16(qEnvironmentVariableIntValue("DWGC_LOCAL_PORT")) : m_port;
    if (!m_sock.bind(QHostAddress::AnyIPv4, localPort)) {
        // 某些 Android 版本要求显式复用，失败后再试一次
        if (!m_sock.bind(QHostAddress::AnyIPv4, localPort,
                         QUdpSocket::ShareAddress | QUdpSocket::ReuseAddressHint)) {
            m_status = QStringLiteral("本机 %1 端口被占用").arg(localPort);
            logLine(m_status);
            emit stateChanged();
            return;
        }
    }

    m_running = true;
    m_lastRxNs = 0;
    m_pending.clear();
    m_profWriteSeq = -1;
    m_rttMs = -1;
    m_poll.start();
    m_watch.start();
    logLine("开始连接 " + m_ip + ":4210");
    setConnected(false, "正在握手…");
    sendReq(0, F_FWVER, 0);   // 首包：让固件记住手机 IP，并测首包 RTT
}

void UdpClient::stop()
{
    m_poll.stop();
    m_watch.stop();
    m_rawPoll.stop();
    m_cfgTimer.stop();
    if (m_cfgBusy) {
        m_cfgBusy = false;
        m_cfgMode = 0;
        m_configStatus = QStringLiteral("已取消（连接断开）");
        emit configChanged();
    }
    if (m_sock.state() != QAbstractSocket::UnconnectedState)
        m_sock.close();
    m_running = false;
    m_pending.clear();
    setConnected(false, "未连接");
}

void UdpClient::refresh()
{
    if (!m_running)
        return;
    sendReq(0, F_DEADZONE, 0);
    sendReq(0, F_MODE, 0);
    sendReq(0, F_RAIL, 0);
    sendReq(0, F_PROFILE, 0);
    sendReq(0, F_FWVER, 0);
}

void UdpClient::setDeadzone(int mv)
{
    // 29—145 mV（= 1450 mV 正向跨度的 2%—10%），与固件 config.h DEADZONE_MIN_MV/MAX_MV 一致（固件 v0.9.56 起）
    sendReq(1, F_DEADZONE, quint16(qBound(29, mv, 145)));
}

void UdpClient::setMode(int mode)
{
    sendReq(1, F_MODE, quint16(qBound(0, mode, 2)));
}

void UdpClient::setProfile(int n)
{
    if (!m_running)
        return;
    sendReq(1, F_PROFILE, quint16(qBound(1, n, 4)));
    m_profWriteSeq = m_seq;   // 记下写请求的 seq：只有它的回包才需要重读参数
}

// ======================= v0.1.7：校准引导 =======================
void UdpClient::setRawPolling(bool on)
{
    if (on) {
        if (!m_rawPoll.isActive()) {
            m_rawPoll.start();
            refreshRaw();
            logLine("校准引导：开始读取实时原始值（250 ms）");
        }
    } else if (m_rawPoll.isActive()) {
        m_rawPoll.stop();
        logLine("校准引导：停止读取实时原始值");
    }
}

void UdpClient::refreshRaw()
{
    if (!m_running)
        return;
    sendReq(0, F_RAW_LX, 0);
    sendReq(0, F_RAW_LY, 0);
    sendReq(0, F_RAW_RX, 0);
    sendReq(0, F_RAW_RY, 0);
    sendReq(0, F_RAW_TRIG, 0);
}

void UdpClient::resetExtremes()
{
    sendReq(1, F_CAL, 1);
}

void UdpClient::applyCalibration()
{
    sendReq(1, F_CAL, 2);
}

void UdpClient::zeroCalibration()
{
    sendReq(1, F_CAL, 3);
}

// ======================= v0.1.7：本地 JSON 配置备份/恢复 =======================
QString UdpClient::configFilePath()
{
#ifdef Q_OS_ANDROID
    const QString pubDir = QStringLiteral("/storage/emulated/0/Android/media/com.dwgc.mobile");
    if (QDir().mkpath(pubDir))
        return pubDir + QStringLiteral("/dwgc_backup.json");
#endif
    const QString privDir = QStandardPaths::writableLocation(QStandardPaths::AppDataLocation);
    QDir().mkpath(privDir);
    return privDir + QStringLiteral("/dwgc_backup.json");
}

void UdpClient::sendCfgGet(quint8 slot)
{
    if (!m_running)
        return;
    QByteArray p(5, '\0');
    p[0] = char(MAGIC_CFG_REQ);
    p[1] = char(++m_cfgSeq);
    p[2] = char(1);      // op=1 读槽
    p[3] = char(slot);
    p[4] = char(0);
    m_sock.writeDatagram(p, QHostAddress(m_ip), m_port);
}

void UdpClient::sendCfgPut(quint8 slot, const QByteArray &blob)
{
    if (!m_running || blob.size() != CFG_BLOB_BYTES)
        return;
    QByteArray p(5 + blob.size(), '\0');
    p[0] = char(MAGIC_CFG_REQ);
    p[1] = char(++m_cfgSeq);
    p[2] = char(2);      // op=2 写槽
    p[3] = char(slot);
    p[4] = char(blob.size());
    memcpy(p.data() + 5, blob.constData(), size_t(blob.size()));
    m_sock.writeDatagram(p, QHostAddress(m_ip), m_port);
}

void UdpClient::abortConfig(const QString &why)
{
    m_cfgTimer.stop();
    m_cfgBusy = false;
    m_cfgMode = 0;
    m_cfgGetMask = 0;
    m_cfgPutMask = 0;
    m_configStatus = why;
    emit configChanged();
    logLine(why);
}

void UdpClient::backupConfig()
{
    if (m_cfgBusy)
        return;
    if (!m_running || !m_connected) {
        m_configStatus = QStringLiteral("设备未连接，无法备份");
        emit configChanged();
        logLine("备份失败：设备未连接");
        return;
    }
    m_cfgBusy = true;
    m_cfgMode = 1;
    m_cfgGetMask = 0x0F;
    for (int i = 0; i < 4; ++i) {
        m_cfgHas[i] = false;
        m_cfgBlob[i].clear();
    }
    m_configStatus = QStringLiteral("正在读取四套档案…");
    emit configChanged();
    logLine("开始备份四套档案到本地 JSON");
    for (quint8 slot = 1; slot <= 4; ++slot)
        sendCfgGet(slot);
    m_cfgTimer.start(1800);
}

void UdpClient::finishBackup()
{
    QJsonObject profiles;
    int count = 0;
    for (int i = 0; i < 4; ++i) {
        const QString key = QStringLiteral("p%1").arg(i + 1);
        if (m_cfgHas[i] && m_cfgBlob[i].size() == CFG_BLOB_BYTES) {
            profiles.insert(key, QJsonValue(QString::fromLatin1(m_cfgBlob[i].toHex().toUpper())));
            ++count;
        } else {
            profiles.insert(key, QJsonValue());
        }
    }
    QJsonObject root;
    root.insert(QStringLiteral("schema"), QStringLiteral("dwgc.backup.v1"));
    root.insert(QStringLiteral("created"), QDateTime::currentDateTime().toString(Qt::ISODate));
    const int ver = m_fwVer > 0 ? m_fwVer : 0;
    root.insert(QStringLiteral("firmware"),
                ver > 0 ? QStringLiteral("v%1.%2").arg(ver / 100)
                              .arg(ver % 100, 2, 10, QLatin1Char('0'))
                        : QStringLiteral("unknown"));
    root.insert(QStringLiteral("activeProfile"), m_profile >= 1 && m_profile <= 4 ? m_profile : 1);
    root.insert(QStringLiteral("profiles"), profiles);

    const QString path = configFilePath();
    QFile f(path);
    bool ok = f.open(QIODevice::WriteOnly | QIODevice::Truncate);
    if (ok) {
        const QByteArray bytes = QJsonDocument(root).toJson(QJsonDocument::Indented);
        ok = (f.write(bytes) == bytes.size());
        f.close();
    }
    m_cfgBusy = false;
    m_cfgMode = 0;
    m_cfgGetMask = 0;
    if (ok) {
        m_configStatus = QStringLiteral("备份完成（%1/4 套）→ %2").arg(count).arg(path);
        logLine(QStringLiteral("配置备份成功：%1/4 套，%2 字节 → %3")
                    .arg(count).arg(QFileInfo(path).size()).arg(path));
    } else {
        m_configStatus = QStringLiteral("备份失败：无法写入 %1").arg(path);
        logLine(m_configStatus);
    }
    emit configChanged();
}

void UdpClient::restoreConfig()
{
    if (m_cfgBusy)
        return;
    if (!m_running || !m_connected) {
        m_configStatus = QStringLiteral("设备未连接，无法恢复");
        emit configChanged();
        logLine("恢复失败：设备未连接");
        return;
    }
    const QString path = configFilePath();
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) {
        m_configStatus = QStringLiteral("恢复失败：找不到备份文件");
        emit configChanged();
        logLine(QStringLiteral("恢复失败：无法打开 %1").arg(path));
        return;
    }
    const QByteArray raw = f.readAll();
    f.close();
    QJsonParseError pe;
    const QJsonDocument doc = QJsonDocument::fromJson(raw, &pe);
    if (pe.error != QJsonParseError::NoError || !doc.isObject()) {
        m_configStatus = QStringLiteral("恢复失败：JSON 解析错误");
        emit configChanged();
        logLine(QStringLiteral("恢复失败：%1（偏移 %2）").arg(pe.errorString()).arg(pe.offset));
        return;
    }
    const QJsonObject root = doc.object();
    if (!root.value(QStringLiteral("schema")).toString().startsWith(QStringLiteral("dwgc.backup"))) {
        m_configStatus = QStringLiteral("恢复失败：不是 DWGC 备份文件");
        emit configChanged();
        logLine("恢复失败：schema 不匹配");
        return;
    }
    const QJsonObject profiles = root.value(QStringLiteral("profiles")).toObject();
    int count = 0;
    for (int i = 0; i < 4; ++i) {
        const QJsonValue v = profiles.value(QStringLiteral("p%1").arg(i + 1));
        m_cfgHas[i] = false;
        m_cfgBlob[i].clear();
        if (!v.isString())
            continue;
        const QByteArray hex = v.toString().toLatin1();
        if (hex.size() != CFG_BLOB_BYTES * 2) {
            m_configStatus = QStringLiteral("恢复失败：p%1 长度不是 92 字节").arg(i + 1);
            emit configChanged();
            logLine(m_configStatus);
            return;
        }
        const QByteArray blob = QByteArray::fromHex(hex);
        if (blob.size() != CFG_BLOB_BYTES) {
            m_configStatus = QStringLiteral("恢复失败：p%1 hex 无效").arg(i + 1);
            emit configChanged();
            logLine(m_configStatus);
            return;
        }
        m_cfgHas[i] = true;
        m_cfgBlob[i] = blob;
        ++count;
    }
    if (count == 0) {
        m_configStatus = QStringLiteral("恢复失败：备份里没有可恢复的档案");
        emit configChanged();
        logLine("恢复失败：备份里没有四套档案");
        return;
    }
    int active = root.value(QStringLiteral("activeProfile")).toInt(m_profile > 0 ? m_profile : 1);
    if (active < 1 || active > 4 || !m_cfgHas[active - 1]) {
        active = 1;
        for (int i = 0; i < 4; ++i) {
            if (m_cfgHas[i]) { active = i + 1; break; }
        }
    }
    m_cfgRestoreProfile = active;
    m_cfgMode = 2;
    m_cfgBusy = true;
    m_cfgPutMask = 0;
    m_configStatus = QStringLiteral("正在恢复 %1 套档案…").arg(count);
    emit configChanged();
    logLine(QStringLiteral("开始从本地 JSON 恢复四套档案（目标档案 %1）").arg(active));
    for (int i = 0; i < 4; ++i) {
        if (!m_cfgHas[i])
            continue;
        m_cfgPutMask |= quint8(1u << i);
        sendCfgPut(quint8(i + 1), m_cfgBlob[i]);
    }
    m_cfgTimer.start(2500);
}

void UdpClient::handleCfgRsp(const QByteArray &d)
{
    if (d.size() < 6)
        return;
    const quint8 op = quint8(d[2]);
    const quint8 slot = quint8(d[3]);
    const quint8 status = quint8(d[4]);
    const quint8 len = quint8(d[5]);
    if (slot < 1 || slot > 4)
        return;
    const quint8 bit = quint8(1u << (slot - 1));

    if (m_cfgMode == 1 && op == 1) {
        if (!(m_cfgGetMask & bit))
            return;
        if (status == 0) {
            if (len != CFG_BLOB_BYTES || d.size() < 6 + len) {
                abortConfig(QStringLiteral("备份失败：p%1 回包长度错误").arg(slot));
                return;
            }
            m_cfgHas[slot - 1] = true;
            m_cfgBlob[slot - 1] = d.mid(6, len);
        } else if (status == 3) {
            m_cfgHas[slot - 1] = false;   // 空槽允许备份为 null
        } else {
            abortConfig(QStringLiteral("备份失败：p%1 读取被拒（code=%2）").arg(slot).arg(status));
            return;
        }
        m_cfgGetMask &= quint8(~bit);
        if (m_cfgGetMask == 0) {
            m_cfgTimer.stop();
            finishBackup();
        }
    } else if (m_cfgMode == 2 && op == 2) {
        if (!(m_cfgPutMask & bit))
            return;
        if (status != 0) {
            abortConfig(QStringLiteral("恢复失败：p%1 写入被拒（code=%2）").arg(slot).arg(status));
            return;
        }
        m_cfgPutMask &= quint8(~bit);
        if (m_cfgPutMask == 0) {
            m_cfgTimer.stop();
            const int active = m_cfgRestoreProfile;
            m_cfgBusy = false;
            m_cfgMode = 0;
            m_configStatus = QStringLiteral("恢复完成：四套已写入，切回档案 %1").arg(active);
            emit configChanged();
            logLine(QStringLiteral("四套档案写入成功，切换至档案 %1").arg(active));
            setProfile(active);   // 回读并切换生效；回包后自动 refresh()
        }
    }
}

// ======================= v0.1.7：固件升级（本地 AP HTTP） =======================
QString UdpClient::firmwareDirectory()
{
    const QString envDir = qEnvironmentVariable("DWGC_FW_DIR");
    if (!envDir.isEmpty()) {
        QDir().mkpath(envDir);
        return envDir;
    }
#ifdef Q_OS_ANDROID
    const QString pubDir = QStringLiteral("/storage/emulated/0/Android/media/com.dwgc.mobile");
    if (QDir().mkpath(pubDir))
        return pubDir;
#endif
    const QString privDir = QStandardPaths::writableLocation(QStandardPaths::AppDataLocation)
                            + QStringLiteral("/firmware");
    QDir().mkpath(privDir);
    return privDir;
}

quint32 UdpClient::crc32Ieee(const QByteArray &data)
{
    quint32 crc = 0xFFFFFFFFu;
    for (unsigned char b : data) {
        crc ^= b;
        for (int i = 0; i < 8; ++i)
            crc = (crc & 1u) ? ((crc >> 1) ^ 0xEDB88320u) : (crc >> 1);
    }
    return ~crc;
}

void UdpClient::refreshFirmwareFiles()
{
    m_fwDir = firmwareDirectory();
    QDir dir(m_fwDir);
    QStringList files = dir.entryList(QStringList() << QStringLiteral("*.bin"), QDir::Files, QDir::Name);
    if (m_fwFiles != files) {
        m_fwFiles = files;
    }
    emit firmwareChanged();
}

void UdpClient::startFirmwareUpgrade(const QString &fileName)
{
    if (m_otaBusy)
        return;
    // v0.1.8：本地 HTTP OTA 接口是固件 v0.9.50 才加的。若当前跑的是 v0.9.49 或更老，
    // 设备上根本没有 /api/ota 服务，发过去只会连接失败/超时；这里直接拦住并说明怎么恢复。
    if (m_fwVer > 0 && m_fwVer < 950) {
        m_otaStatus = QStringLiteral("当前固件 v%1 不支持本地 HTTP OTA（该功能从 v0.9.50 才有）。请先用 USB 烧录 v0.9.50 或更高版本，再回到 App 里升级。")
                          .arg(m_fwVer);
        logLine(m_otaStatus);
        emit otaChanged();
        return;
    }
    const QString base = QFileInfo(fileName).fileName();
    if (base.isEmpty()) {
        m_otaStatus = QStringLiteral("请先选择固件文件");
        emit otaChanged();
        return;
    }
    const QString path = m_fwDir + QLatin1Char('/') + base;
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) {
        m_otaStatus = QStringLiteral("打不开固件文件：%1").arg(path);
        emit otaChanged();
        logLine(m_otaStatus);
        return;
    }
    const QByteArray data = f.readAll();
    f.close();
    if (data.size() < 4096 || quint8(data.at(0)) != 0xE9) {
        m_otaStatus = QStringLiteral("不是有效的 ESP32 固件镜像（需 .bin 且首字节 0xE9）");
        emit otaChanged();
        logLine(m_otaStatus);
        return;
    }
    const quint32 crc = crc32Ieee(data);
    const QString ip = m_ip.trimmed().isEmpty() ? QStringLiteral("192.168.4.1") : m_ip.trimmed();
    QUrl url(QStringLiteral("http://%1/api/ota").arg(ip));
    QUrlQuery q;
    q.addQueryItem(QStringLiteral("size"), QString::number(data.size()));
    q.addQueryItem(QStringLiteral("crc32"), QString::number(crc));
    q.addQueryItem(QStringLiteral("name"), base);
    url.setQuery(q);

    m_otaBusy = true;
    m_otaProgress = 0.0;
    m_otaStatus = QStringLiteral("正在上传 %1（%2 字节，CRC32 %3）…").arg(base).arg(data.size()).arg(crc);
    emit otaChanged();
    logLine(QStringLiteral("开始本地 AP OTA：%1，%2 字节，CRC32 %3 → %4")
                .arg(base).arg(data.size()).arg(crc).arg(url.toString(QUrl::RemoveQuery)));

    auto *multi = new QHttpMultiPart(QHttpMultiPart::FormDataType);
    QHttpPart part;
    part.setHeader(QNetworkRequest::ContentTypeHeader, QStringLiteral("application/octet-stream"));
    part.setHeader(QNetworkRequest::ContentDispositionHeader,
                   QStringLiteral("form-data; name=\"firmware\"; filename=\"%1\"").arg(base));
    part.setBody(data);
    multi->append(part);

    QNetworkRequest req(url);
    // v0.1.9 口径：UA 版本取 applicationVersion()（main.cpp 设定，与 CMakeLists QT_ANDROID_VERSION_NAME 一致），不再写死
    req.setHeader(QNetworkRequest::UserAgentHeader,
                  QStringLiteral("DWGC_Mobile/%1").arg(QCoreApplication::applicationVersion()));
    req.setTransferTimeout(60000);
    QNetworkReply *reply = m_nam.post(req, multi);
    multi->setParent(reply);

    connect(reply, &QNetworkReply::uploadProgress, this, [this](qint64 sent, qint64 total) {
        if (total > 0) {
            m_otaProgress = qBound(0.0, double(sent) / double(total), 1.0);
            emit otaChanged();
        }
    });
    connect(reply, &QNetworkReply::finished, this, [this, reply]() {
        const QByteArray body = reply->readAll();
        const int httpCode = reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt();
        const QJsonObject obj = QJsonDocument::fromJson(body).object();
        const bool ok = obj.value(QStringLiteral("ok")).toBool(false);
        QString state = obj.value(QStringLiteral("state")).toString();
        const bool netOk = (reply->error() == QNetworkReply::NoError);
        m_otaBusy = false;
        if (netOk && httpCode == 200 && ok) {
            m_otaProgress = 1.0;
            m_otaStatus = QStringLiteral("升级成功，设备校验通过并重启中…");
            logLine(QStringLiteral("固件上传成功：%1（%2 字节，CRC32 %3），设备重启中")
                        .arg(obj.value(QStringLiteral("version")).toString())
                        .arg(obj.value(QStringLiteral("got")).toInt())
                        .arg(quint32(obj.value(QStringLiteral("crc32")).toDouble())));
        } else {
            if (state.isEmpty())
                state = reply->errorString();
            m_otaStatus = QStringLiteral("升级失败：%1").arg(state);
            logLine(QStringLiteral("固件升级失败：%1%2")
                        .arg(state, httpCode > 0 ? QStringLiteral("（HTTP %1）").arg(httpCode) : QString()));
        }
        emit otaChanged();
        reply->deleteLater();
    });
}

void UdpClient::sendReq(quint8 cmd, quint8 field, quint16 val)
{
    if (!m_running)
        return;
    QByteArray p(8, '\0');
    p[0] = char(MAGIC_REQ);
    p[1] = char(++m_seq);
    p[2] = char(cmd);
    p[3] = char(field);
    p[4] = char(val & 0xFF);
    p[5] = char((val >> 8) & 0xFF);
    // 设备长时间离线时每秒一问会积累待确认项；只保留最近 32 个，避免 QHash 无界增长。
    if (m_pending.size() > 32)
        m_pending.clear();
    m_pending.insert(m_seq, m_clock.nsecsElapsed());
    m_sock.writeDatagram(p, QHostAddress(m_ip), m_port);
}

void UdpClient::sendToPeer(const QByteArray &d)
{
    const QHostAddress peer = m_sock.peerAddress();
    const quint16 port = m_sock.peerPort();
    if (!peer.isNull())
        m_sock.writeDatagram(d, peer, port ? port : m_port);
}

void UdpClient::addRttSample(int ms)
{
    if (ms < 0)
        return;
    m_rtt.append({ m_clock.elapsed(), ms });
    if (m_rtt.size() > 100000)
        m_rtt.remove(0, m_rtt.size() - 100000);
    recomputeRttStats();
    emit rttStatsChanged();
}

void UdpClient::recomputeRttStats()
{
    const int n = int(m_rtt.size());
    if (n == 0) {
        m_rttMin = m_rttP50 = m_rttP95 = m_rttMax = 0;
        return;
    }
    QVector<int> v;
    v.reserve(n);
    for (const RttSample &s : m_rtt)
        v.append(s.ms);
    std::sort(v.begin(), v.end());
    m_rttMin = v.first();
    m_rttMax = v.last();
    // 最近秩法：P50 = 升序第 ceil(0.50·n) 个，P95 = 第 ceil(0.95·n) 个（1 起算）
    m_rttP50 = v.at((50 * n + 99) / 100 - 1);
    m_rttP95 = v.at((95 * n + 99) / 100 - 1);
}

void UdpClient::resetRttStats()
{
    m_rtt.clear();
    m_rttMin = m_rttP50 = m_rttP95 = m_rttMax = 0;
    emit rttStatsChanged();
    logLine("RTT 统计已清零");
}

void UdpClient::exportRttCsv()
{
    if (m_rtt.isEmpty()) {
        logLine("RTT 统计为空，无可导出样本");
        return;
    }

    QString csv;
    csv.reserve(m_rtt.size() * 20 + 64);
    csv += QStringLiteral("idx,t_s,rtt_ms\n");
    for (int i = 0; i < m_rtt.size(); ++i) {
        csv += QString::number(i + 1) + ','
             + QString::number(double(m_rtt.at(i).t) / 1000.0, 'f', 3) + ','
             + QString::number(m_rtt.at(i).ms) + '\n';
    }

    // 优先写公共媒体目录 Android/media/<包名>：不需要存储权限，文件管理器/USB 可见；
    // 写不进去时退回应用私有目录（需 adb 才能取出）。
    const QString pkg = QStringLiteral("com.dwgc.mobile");
    const QString pubDir = QStringLiteral("/storage/emulated/0/Android/media/") + pkg;
    QString path = pubDir + QStringLiteral("/m32_rtt.csv");
    bool ok = false;
    if (QDir().mkpath(pubDir)) {
        QFile f(path);
        if (f.open(QIODevice::WriteOnly | QIODevice::Truncate | QIODevice::Text)) {
            ok = (f.write(csv.toUtf8()) > 0);
            f.close();
        }
    }
    if (!ok) {
        const QString privDir = QStandardPaths::writableLocation(QStandardPaths::AppDataLocation);
        QDir().mkpath(privDir);
        path = privDir + QStringLiteral("/m32_rtt.csv");
        QFile f(path);
        if (f.open(QIODevice::WriteOnly | QIODevice::Truncate | QIODevice::Text)) {
            ok = (f.write(csv.toUtf8()) > 0);
            f.close();
        }
    }

    if (ok) {
        logLine(QString("已导出 %1 条 RTT → %2（P50 %3 / P95 %4 / max %5 ms）")
                    .arg(m_rtt.size()).arg(path)
                    .arg(m_rttP50).arg(m_rttP95).arg(m_rttMax));
    } else {
        logLine("导出失败：无法写入 m32_rtt.csv");
    }
}

void UdpClient::handleAckRsp(const QByteArray &d)
{
    const quint8 seq   = quint8(d[1]);
    const quint8 field = quint8(d[2]);
    const quint16 val  = quint16(quint8(d[3])) | (quint16(quint8(d[4])) << 8);
    const quint8 result = quint8(d[5]);

    const auto it = m_pending.constFind(seq);
    const bool profWriteReply = (field == F_PROFILE && m_profWriteSeq == seq);
    if (profWriteReply)
        m_profWriteSeq = -1;
    if (it != m_pending.constEnd()) {
        const int ms = int((m_clock.nsecsElapsed() - it.value()) / 1000000);
        m_pending.erase(it);
        if (m_rttMs != ms) {
            m_rttMs = ms;
            emit rttChanged();
        }
        addRttSample(ms);
    }

    if (result != 0) {
        if (field == F_CAL) {
            logLine(result == 4 ? QStringLiteral("校准被拒：原始中位不合理（检查接线或摇杆是否回中）")
                                : QStringLiteral("校准命令被拒绝（code=%1）").arg(result));
            emit calibrationFinished(int(val), int(result));
            setConnected(true, QString("已连接 · RTT %1 ms").arg(m_rttMs));
            return;
        }
        if (field >= F_RAW_LX && field <= F_RAW_TRIG) {
            // 旧固件不支持 raw mV 字段时静默忽略，避免校准轮询刷屏
            setConnected(true, QString("已连接 · RTT %1 ms").arg(m_rttMs));
            return;
        }
        logLine(QString("参数%1 被拒绝（code=%2）").arg(field).arg(result));
        refresh();
        return;
    }

    bool changed = false;
    bool rawChangedFlag = false;
    switch (field) {
    case F_DEADZONE:
        if (m_deadzone != int(val)) { m_deadzone = int(val); changed = true; }
        break;
    case F_MODE:
        if (m_mode != int(val)) { m_mode = int(val); changed = true; }
        break;
    case F_RAIL:
        if (m_railMv != int(val)) { m_railMv = int(val); changed = true; }
        break;
    case F_PROFILE:
        if (m_profile != int(val)) { m_profile = int(val); changed = true; }
        break;
    case F_FWVER:
        if (m_fwVer != int(val)) { m_fwVer = int(val); changed = true; }
        break;
    case F_CAL:
        if (val == 1)
            logLine("已清空极值记录：请把左右摇杆推到底转 2–3 圈，扳机前后各推到底");
        else if (val == 2)
            logLine("一键校准完成：零点与实测极值已写入 NVS");
        else if (val == 3)
            logLine("中位校准完成：仅更新五路零点（极值保持不变）");
        emit calibrationFinished(int(val), int(result));
        break;
    case F_RAW_LX:
        if (m_rawLx != int(val)) { m_rawLx = int(val); rawChangedFlag = true; }
        break;
    case F_RAW_LY:
        if (m_rawLy != int(val)) { m_rawLy = int(val); rawChangedFlag = true; }
        break;
    case F_RAW_RX:
        if (m_rawRx != int(val)) { m_rawRx = int(val); rawChangedFlag = true; }
        break;
    case F_RAW_RY:
        if (m_rawRy != int(val)) { m_rawRy = int(val); rawChangedFlag = true; }
        break;
    case F_RAW_TRIG:
        if (m_rawTrig != int(val)) { m_rawTrig = int(val); rawChangedFlag = true; }
        break;
    default:
        break;
    }
    if (changed)
        emit paramsChanged();
    if (rawChangedFlag)
        emit rawChanged();

    // 0xA9 的档案应答只带套号；切套后固件里的死区/模式已经换成那套的值，必须再读一遍，
    // 否则界面一直显示旧套的数值（「选自定义后死区显示不对」就是这么来的）。
    // v0.1.3：只认「写档案」的回包（profWriteReply），定时轮询读回包不再触发 refresh，
    // 否则 refresh→读档案→回包→refresh 形成自激循环，App 自己灌自己。
    if (profWriteReply && result == 0)
        refresh();

    if (!m_connected) {
        logLine(QString("收到参数应答，设备在线（RTT %1 ms）").arg(m_rttMs));
        refresh();   // v0.1.7：首次连上立刻补齐档案/死区/模式，避免刚连接就备份时档案号未知
    }
    setConnected(true, QString("已连接 · RTT %1 ms").arg(m_rttMs));
}

void UdpClient::onReadyRead()
{
    while (m_sock.hasPendingDatagrams()) {
        QNetworkDatagram dg = m_sock.receiveDatagram();
        const QByteArray d = dg.data();
        if (d.size() < 2)
            continue;

        const QHostAddress from = dg.senderAddress();
        const quint16 fromPort = quint16(dg.senderPort());
        m_lastRxNs = m_clock.nsecsElapsed();

        const quint8 magic = quint8(d[0]);
        if (magic == MAGIC_DATA && d.size() >= 16) {
            const uchar *p = reinterpret_cast<const uchar *>(d.constData());
            m_x  = qFromLittleEndian<qint16>(p + 4);
            m_y  = qFromLittleEndian<qint16>(p + 6);
            m_x2 = qFromLittleEndian<qint16>(p + 8);
            m_y2 = qFromLittleEndian<qint16>(p + 10);
            m_trig = qFromLittleEndian<qint16>(p + 12);
            m_buttons = p[14];
            if (!m_axesTimer.isActive())
                m_axesTimer.start();
        } else if (magic == MAGIC_HB && d.size() >= 16) {
            const uchar *p = reinterpret_cast<const uchar *>(d.constData());
            const int hbMode = p[11];
            const int hbRail = qFromLittleEndian<quint16>(p + 8);
            if (hbMode != m_mode || hbRail != m_railMv) {
                m_mode = hbMode;
                m_railMv = hbRail;
                emit paramsChanged();
            }
            const char ack[2] = { char(MAGIC_ACK), 0x01 };
            m_sock.writeDatagram(ack, 2, from, fromPort);
            if (!m_connected) {
                logLine("收到心跳，链路已建立");
                refresh();   // v0.1.7：首次连上立刻读当前档案等参数
            }
            setConnected(true, QString("已连接 · RTT %1 ms").arg(qMax(0, m_rttMs)));
        } else if (magic == MAGIC_RSP && d.size() >= 8) {
            handleAckRsp(d);
        } else if (magic == MAGIC_CFG_RSP && d.size() >= 6) {
            // v0.1.7：四套档案整包读取/写入确认（不参与 RTT 样本）
            handleCfgRsp(d);
        }
    }
}

void UdpClient::onWatchdog()
{
    if (!m_running)
        return;
    const qint64 now = m_clock.nsecsElapsed();
    // v0.1.6：阈值 1.2 s（原先 1.3 s），给测试手册「断电 1.5 s 内变红」留 250 ms 余量。
    const bool alive = m_lastRxNs > 0 && (now - m_lastRxNs) < 1200000000LL;
    if (!alive)
        setConnected(false, "等待设备…动一下摇杆或按键，或检查是否连上 DWGC-AP");
}

void UdpClient::onPoll()
{
    if (!m_running)
        return;

    // 每秒一问：既做保活（让固件持续记住手机 IP），也刷新 RTT。
    sendReq(0, F_FWVER, 0);

    // 每 5 秒把参数全部对一遍，防止云端/串口改过后界面显示旧值。
    static int tick = 0;
    if (++tick % 5 == 0)
        refresh();
}