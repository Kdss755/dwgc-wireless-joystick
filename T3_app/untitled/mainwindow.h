#ifndef MAINWINDOW_H
#define MAINWINDOW_H

#include <QMainWindow>
#include <QHash>
#include "onenetclient.h"
#include "fireguard.h"

class QLabel;
class QPushButton;
class QCheckBox;
class QDoubleSpinBox;
class QLineEdit;
class QTextEdit;
class QTimer;
class QProgressBar;
class TrendChart;

/**
 * 主界面
 *  温湿度实时卡片 / 趋势曲线 / 预警阈值 / 远程控制（LED、蜂鸣器、自定义命令） / 日志
 *  界面全部代码布局，手机端不依赖 .ui
 */
class MainWindow : public QMainWindow
{
    Q_OBJECT
public:
    explicit MainWindow(QWidget *parent = nullptr);
    ~MainWindow() override;

private slots:
    void onPoll();
    void onReadings(const OneNetReading &reading);
    void onDeviceStatus(int status, const QString &lastConnection);
    void onClientError(const QString &message);
    void onSwitchSent(const QString &identifier, bool ok, const QString &message);
    void onCommandSent(bool ok, const QString &message);
    void onBusyChanged(bool busy);
    void onSettings();
    void onToggleLed(bool wantOn);
    void onToggleBuzzer(bool wantOn);
    void onSendCommand();
    void onAlarmBlink();
    void onLinkBlink();
    void onSimTick();                       // 演示数据：每秒造一组姿态/烟雾/火焰
    void onPowerToggle(bool wantOn);        // 手动通/断设备电源
    void onSafetyThresholdChanged();        // 安全阈值改动后刷新判定

private:
    void buildUi();
    void applyTheme();
    void loadSettings();
    void saveSettings();

    void log(const QString &text);
    void setOnline(bool on);
    void updateStatusChip();
    void evaluateAlarm(bool hasTemp, double temp, bool hasHum, double hum);
    void pushSwitch(const QString &identifier, bool on);
    void updateControlTexts();

    // ---- 姿态 / 火情 / 损失 ----
    void runGuard(const GuardInput &in);            // 统一入口：算 dt、评估、刷新界面、决定断电
    void updateSafetyUi(const GuardDecision &dec);  // 只刷新界面
    void refreshGuardConfig();                      // 把界面阈值写进 FireGuard
    void pushPower(bool on);                        // 下发电源属性（不节流，断电要即时）

    OneNetClient *m_client = nullptr;
    OneNetConfig  m_cfg;
    QTimer *m_pollTimer = nullptr;
    QTimer *m_blinkTimer = nullptr;
    QTimer *m_linkTimer  = nullptr;
    QTimer *m_statusTimer = nullptr;      // 设备在线状态，比读数慢一档查

    // 顶栏
    QLabel *m_statusChip  = nullptr;
    QLabel *m_lastUpdate  = nullptr;
    QPushButton *m_btnRefresh  = nullptr;
    QPushButton *m_btnSettings = nullptr;

    // 数据卡片
    QLabel *m_tempValue = nullptr;
    QLabel *m_humValue  = nullptr;

    // 预警
    QLabel *m_alarmBanner = nullptr;
    QCheckBox *m_chkAlarmEnabled = nullptr;
    QCheckBox *m_chkAutoLink     = nullptr;
    QCheckBox *m_chkBlink        = nullptr;
    QDoubleSpinBox *m_tempHigh = nullptr;
    QDoubleSpinBox *m_tempLow  = nullptr;
    QDoubleSpinBox *m_humHigh  = nullptr;
    QDoubleSpinBox *m_humLow   = nullptr;

    // 控制
    QPushButton *m_btnLed    = nullptr;
    QPushButton *m_btnBuzzer = nullptr;
    QLineEdit   *m_cmdEdit   = nullptr;
    QPushButton *m_btnSend   = nullptr;

    // 图表与日志
    TrendChart *m_chart   = nullptr;
    QTextEdit  *m_logView = nullptr;

    // ---- 姿态 / 火情 / 损失 ----
    QLabel       *m_tiltValue   = nullptr;   // 合成倾角大数字
    QLabel       *m_tiltChip    = nullptr;   // 放置安全 / 不安全
    QLabel       *m_tiltSub     = nullptr;   // 俯仰/横滚分量
    QLabel       *m_smokeValue  = nullptr;
    QLabel       *m_flameValue  = nullptr;
    QLabel       *m_fireBanner  = nullptr;   // 火情等级横幅
    QProgressBar *m_lossBar     = nullptr;
    QLabel       *m_lossText    = nullptr;
    QPushButton  *m_btnPower    = nullptr;   // 设备电源通/断
    QCheckBox    *m_chkAutoPower = nullptr;  // 火情自动断电
    QCheckBox    *m_chkSim       = nullptr;  // 演示数据（不联网，用于验证逻辑）
    QDoubleSpinBox *m_tiltLimit  = nullptr;
    QDoubleSpinBox *m_smokeWarn  = nullptr;
    QDoubleSpinBox *m_smokeFire  = nullptr;
    QDoubleSpinBox *m_lossLimit  = nullptr;
    QTimer *m_simTimer = nullptr;

    FireGuard m_guard;
    qint64    m_lastGuardMs  = 0;             // 上次评估时刻，用来算损失累计的 dt
    bool      m_powerOn      = true;          // 本地认为的设备电源状态
    bool      m_powerCut     = false;         // 是否已因火情切过电（避免重复下发）
    bool      m_simOn        = false;         // 演示模式
    int       m_simTick      = 0;             // 演示推进秒数
    FireLevel m_lastLevel    = FireLevel::Safe;
    bool      m_lastLossLog  = false;         // 「不值得挽救」只记录一次

    // 运行状态
    bool    m_online      = false;           // 云端接口是否请求成功（不等于设备在线）
    int     m_deviceStatus = -1;             // -1 未知 / 0 离线 / 1 在线 / 2 未激活
    QString m_lastConnection;                // 云端给的最后连接时间
    bool    m_alarmActive = false;
    bool    m_blinkOn     = false;
    bool    m_ledOn       = false;
    bool    m_buzzerOn    = false;
    bool    m_linkState   = false;
    QString m_lastError;
    qint64  m_lastSampleMs = -1;              // 上一次采样的云端时间戳，用来去重
    QHash<QString, qint64> m_lastSwitchMs;   // 每个标识的下发节流时间
};

#endif // MAINWINDOW_H
