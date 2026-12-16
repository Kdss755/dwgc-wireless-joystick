#ifndef ONENETCLIENT_H
#define ONENETCLIENT_H

#include <QObject>
#include <QString>
#include <QDateTime>
#include <QVariant>
#include <QVariantMap>
#include <functional>

class QNetworkAccessManager;
class QNetworkReply;
class QNetworkRequest;
class QUrl;

/**
 * OneNET 接口模式
 *  ThingModel —— 新版物模型（OneJSON），走 iot-api.heclouds.com/thingmodel
 *  DataStream —— 旧版数据流（datastream），走 api.heclouds.com/devices/{id}
 */
enum class ApiMode { ThingModel, DataStream };

/** 云端连接与功能点配置，全部来自 App 内设置页（QSettings 持久化） */
struct OneNetConfig
{
    ApiMode mode        = ApiMode::ThingModel;
    QString baseUrl     = QStringLiteral("https://iot-api.heclouds.com");
    QString productId   = QStringLiteral("Emmy79L1pK");   // 产品ID
    QString deviceName  = QStringLiteral("device");      // 设备名
    QString accessKey;                                   // API 访问密钥（用于自动签名）
    // 直接粘贴现成的 Authorization（本机实测：设备级 token 也能查属性，有效期到 et 为止）
    QString rawToken  = QStringLiteral(
        "version=2018-10-31&res=products%2FEmmy79L1pK%2Fdevices%2Fdevice"
        "&et=1798646400&method=md5&sign=p26JlUZbTauqP1Wj1G29Rw%3D%3D");
    // 旧版数据流模式专用
    QString deviceId;
    QString apiKey;
    // 物模型功能点标识（按设备实际物模型填写，本机实测温度=tmp、湿度=Humi）
    QString tempId      = QStringLiteral("tmp");
    QString humId       = QStringLiteral("Humi");
    QString ledId       = QStringLiteral("LED");
    QString buzzerId    = QStringLiteral("Buzzer");
    QString cmdId       = QStringLiteral("cmd");         // 自定义命令用的 string 属性
    // 姿态 / 火情 / 电源（6轴上传 pitch、roll 分量，App 合成倾角）
    QString pitchId     = QStringLiteral("pitch");
    QString rollId      = QStringLiteral("roll");
    QString smokeId     = QStringLiteral("smoke");
    QString flameId     = QStringLiteral("flame");
    QString powerId     = QStringLiteral("power");       // bool，写 false 即断电
    int     pollSeconds = 5;                             // 轮询间隔
};

/** 一次采样结果 */
struct OneNetReading
{
    bool      valid          = false;
    bool      hasTemperature = false;
    bool      hasHumidity    = false;
    double    temperature    = 0.0;
    double    humidity       = 0.0;
    bool      hasLed         = false;   // 云端 LED 当前状态（用于界面同步）
    bool      ledOn          = false;
    bool      hasBuzzer      = false;
    bool      buzzerOn       = false;
    // 姿态：6 轴传感器上传两个角度分量，合成倾角在 App 侧算
    bool      hasPitch       = false;
    double    pitch          = 0.0;     // 俯仰角 (°)
    bool      hasRoll        = false;
    double    roll           = 0.0;     // 横滚角 (°)
    // 火情
    bool      hasSmoke       = false;
    double    smoke          = 0.0;     // 烟雾浓度 ppm
    bool      hasFlame       = false;
    int       flame          = 0;       // 0 无火 / 1 检测到火焰
    // 电源
    bool      hasPower       = false;
    bool      powerOn        = true;    // 继电器是否通电
    QDateTime time;                     // 上报时间（云端给的）
    QDateTime localTime;                // 本地收到时间
};

/**
 * OneNET HTTP 客户端
 *  - 查询温湿度（新/旧接口自动分派）
 *  - 写开关型属性（LED / 蜂鸣器）
 *  - 写任意属性（自定义命令）
 *  - 旧版模式直接下发命令字符串
 * 所有请求串行化，p_pending 计数控制，避免 5 秒轮询叠请求。
 */
class OneNetClient : public QObject
{
    Q_OBJECT
public:
    explicit OneNetClient(QObject *parent = nullptr);
    ~OneNetClient() override;

    void setConfig(const OneNetConfig &cfg);
    OneNetConfig config() const { return m_cfg; }

    /** 拉取一次温湿度（上一次未回来时直接忽略，防堆积） */
    void fetchReadings();

    /**
     * 查询设备在线状态（跟温湿度是两条链路，必须分开看）
     * 新版走 /device/detail 的 status 字段：0 离线 / 1 在线 / 2 未激活
     * 旧版走 /devices/{id} 的 online 布尔
     */
    void fetchDeviceStatus();

    /** 写一个开关属性，内部按模式分派 */
    void setSwitch(const QString &identifier, bool on);

    /** 写任意属性值（name=value） */
    void writeProperty(const QString &identifier, const QVariant &value);

    /** 发自定义命令字符串 */
    void sendCommand(const QString &text);

    int pendingCount() const { return m_pending; }

signals:
    void readingsReady(const OneNetReading &reading);
    /** status: -1 未知 / 0 离线 / 1 在线 / 2 未激活 */
    void deviceStatusReady(int status, const QString &lastConnection);
    void switchSent(const QString &identifier, bool ok, const QString &message);
    void commandSent(bool ok, const QString &message);
    void errorOccurred(const QString &message);
    void busyChanged(bool busy);

private:
    QString apiBase() const;
    QString buildAuthorization(const QString &res) const;
    QNetworkRequest makeRequest(const QUrl &url, bool jsonBody) const;

    void fetchThingModel();
    void fetchDataStream();

    /** 新版接口写单个属性（内部统一走 set-device-property） */
    void postSetProperty(const QString &identifier, const QVariant &value,
                         const std::function<void(bool, const QString &)> &onResult);
    void parseThingModel(const QJsonObject &root);
    void parseDataStream(const QJsonObject &root);

    /**
     * 统一挂接 finished：处理网络错误、解析 JSON、按模式判断业务错误码，
     * 成功时回调 onOk。自动 deleteLater 并维护 m_pending。
     */
    void attachHandler(QNetworkReply *reply, const QString &action,
                       const std::function<void(const QJsonObject &)> &onOk,
                       const std::function<void()> &onDone = {});

    OneNetConfig m_cfg;
    QNetworkAccessManager *m_nam = nullptr;
    int m_pending = 0;
    bool m_fetchBusy  = false;   // 读数请求在途（与状态查询互不影响）
    bool m_statusBusy = false;   // 状态查询在途
};

#endif // ONENETCLIENT_H
