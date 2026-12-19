#pragma once

#include <QObject>
#include <QUdpSocket>
#include <QElapsedTimer>
#include <QHash>
#include <QTimer>
#include <QStringList>
#include <QVector>

// DWGC 手机端链路层：
//   接收 0xA5 数据帧 / 0xA6 心跳，收到心跳回 0xA7；
//   参数读写用 0xA8（请求）/ 0xA9（应答），8 字节定长，顺带测 RTT。
class UdpClient : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool connected READ connected NOTIFY stateChanged)
    Q_PROPERTY(QString status READ status NOTIFY stateChanged)
    Q_PROPERTY(QString logText READ logText NOTIFY logChanged)
    Q_PROPERTY(int x READ x NOTIFY axesChanged)
    Q_PROPERTY(int y READ y NOTIFY axesChanged)
    Q_PROPERTY(int x2 READ x2 NOTIFY axesChanged)
    Q_PROPERTY(int y2 READ y2 NOTIFY axesChanged)
    Q_PROPERTY(int trig READ trig NOTIFY axesChanged)
    Q_PROPERTY(int buttons READ buttons NOTIFY axesChanged)
    Q_PROPERTY(int railMv READ railMv NOTIFY paramsChanged)
    Q_PROPERTY(int deadzone READ deadzone NOTIFY paramsChanged)
    Q_PROPERTY(int mode READ mode NOTIFY paramsChanged)
    Q_PROPERTY(int profile READ profile NOTIFY paramsChanged)
    Q_PROPERTY(int fwVer READ fwVer NOTIFY paramsChanged)
    Q_PROPERTY(int rttMs READ rttMs NOTIFY rttChanged)
    // RTT 样本统计（M32 验收口径：100 次样本的 P95 ≤ 200 ms）
    Q_PROPERTY(int rttCount READ rttCount NOTIFY rttStatsChanged)
    Q_PROPERTY(int rttMin READ rttMin NOTIFY rttStatsChanged)
    Q_PROPERTY(int rttP50 READ rttP50 NOTIFY rttStatsChanged)
    Q_PROPERTY(int rttP95 READ rttP95 NOTIFY rttStatsChanged)
    Q_PROPERTY(int rttMax READ rttMax NOTIFY rttStatsChanged)

public:
    explicit UdpClient(QObject *parent = nullptr);
    ~UdpClient() override;

    bool connected() const { return m_connected; }
    QString status() const { return m_status; }
    QString logText() const { return m_log.join('\n'); }
    int x() const { return m_x; }
    int y() const { return m_y; }
    int x2() const { return m_x2; }
    int y2() const { return m_y2; }
    int trig() const { return m_trig; }
    int buttons() const { return m_buttons; }
    int railMv() const { return m_railMv; }
    int deadzone() const { return m_deadzone; }
    int mode() const { return m_mode; }
    int profile() const { return m_profile; }
    int fwVer() const { return m_fwVer; }
    int rttMs() const { return m_rttMs; }
    int rttCount() const { return m_rtt.size(); }
    int rttMin() const { return m_rttMin; }
    int rttP50() const { return m_rttP50; }
    int rttP95() const { return m_rttP95; }
    int rttMax() const { return m_rttMax; }

    Q_INVOKABLE void start(const QString &ip);
    Q_INVOKABLE void stop();
    Q_INVOKABLE void refresh();
    Q_INVOKABLE void setDeadzone(int mv);
    Q_INVOKABLE void setMode(int mode);
    Q_INVOKABLE void setProfile(int n);
    Q_INVOKABLE void resetRttStats();
    Q_INVOKABLE void exportRttCsv();

signals:
    void stateChanged();
    void logChanged();
    void axesChanged();
    void paramsChanged();
    void rttChanged();
    void rttStatsChanged();

private slots:
    void onReadyRead();
    void onPoll();
    void onWatchdog();

private:
    void sendReq(quint8 cmd, quint8 field, quint16 val);
    void sendToPeer(const QByteArray &d);
    void handleAckRsp(const QByteArray &d);
    void logLine(const QString &s);
    void setConnected(bool on, const QString &why);
    void addRttSample(int ms);
    void recomputeRttStats();

    // 一条 RTT 样本：t 为开机以来的毫秒数（用于 CSV 对照），ms 为 0xA8→0xA9 往返
    struct RttSample { qint64 t; int ms; };
    QVector<RttSample> m_rtt;
    int m_rttMin = 0, m_rttP50 = 0, m_rttP95 = 0, m_rttMax = 0;

    QUdpSocket m_sock;
    QTimer m_poll;
    QTimer m_watch;                  // v0.1.5：50 ms 断链看门狗（保证断电 1.5 s 内变红）
    QTimer m_axesTimer;              // 轴值刷新节流：0xA5 100 Hz 收，界面最多 25 Hz 通知
    QElapsedTimer m_clock;
    QHash<int, qint64> m_pending;   // seq -> 发送时刻(ns)

    QString m_ip;
    quint16 m_port = 4210;
    bool m_running = false;
    bool m_connected = false;
    QString m_status = QStringLiteral("未连接");

    quint8 m_seq = 0;
    quint8 m_dzSeq = 0;
    quint8 m_modeSeq = 0;
    quint8 m_profSeq = 0;
    // v0.1.3：只有「写档案」那一条请求的回包才触发 refresh()。
    //   原来对任何 F_PROFILE 回包（含每 5 s 定时轮询的读回包）都 refresh()，
    //   而 refresh() 本身又读 F_PROFILE → 读→refresh→读 自激死循环，
    //   App 自己把自己灌满，界面卡顿、RTT 被抬高。
    int m_profWriteSeq = -1;

    qint64 m_lastRxNs = 0;
    QStringList m_log;

    int m_x = 0, m_y = 0, m_x2 = 0, m_y2 = 0, m_trig = 0, m_buttons = 0;
    int m_railMv = 0, m_deadzone = 0, m_mode = 0, m_profile = 0, m_fwVer = 0;
    int m_rttMs = -1;
};