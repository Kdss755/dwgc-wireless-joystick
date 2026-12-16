#include "udpclient.h"

#include <QHostAddress>
#include <QNetworkDatagram>
#include <QtEndian>
#include <QDateTime>

static constexpr quint8 MAGIC_DATA = 0xA5;
static constexpr quint8 MAGIC_HB   = 0xA6;
static constexpr quint8 MAGIC_ACK  = 0xA7;
static constexpr quint8 MAGIC_REQ  = 0xA8;
static constexpr quint8 MAGIC_RSP  = 0xA9;

// 参数字段，与固件 handleParamReq() 的 switch 保持一致
enum Field : quint8 {
    F_DEADZONE = 1,
    F_MODE     = 2,
    F_RAIL     = 3,
    F_PROFILE  = 4,
    F_FWVER    = 6,
};

UdpClient::UdpClient(QObject *parent)
    : QObject(parent)
{
    m_clock.start();
    connect(&m_sock, &QUdpSocket::readyRead, this, &UdpClient::onReadyRead);
    m_poll.setInterval(1000);
    connect(&m_poll, &QTimer::timeout, this, &UdpClient::onPoll);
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

    if (!m_sock.bind(QHostAddress::AnyIPv4, m_port)) {
        // 某些 Android 版本要求显式复用，失败后再试一次
        if (!m_sock.bind(QHostAddress::AnyIPv4, m_port,
                         QUdpSocket::ShareAddress | QUdpSocket::ReuseAddressHint)) {
            m_status = "本机 4210 端口被占用";
            logLine(m_status);
            emit stateChanged();
            return;
        }
    }

    m_running = true;
    m_lastRxNs = 0;
    m_pending.clear();
    m_rttMs = -1;
    m_poll.start();
    logLine("开始连接 " + m_ip + ":4210");
    setConnected(false, "正在握手…");
    sendReq(0, F_FWVER, 0);   // 首包：让固件记住手机 IP，并测首包 RTT
}

void UdpClient::stop()
{
    m_poll.stop();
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
    sendReq(1, F_DEADZONE, quint16(qBound(10, mv, 400)));
}

void UdpClient::setMode(int mode)
{
    sendReq(1, F_MODE, quint16(qBound(0, mode, 2)));
}

void UdpClient::setProfile(int n)
{
    sendReq(1, F_PROFILE, quint16(qBound(1, n, 4)));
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

void UdpClient::handleAckRsp(const QByteArray &d)
{
    const quint8 seq   = quint8(d[1]);
    const quint8 field = quint8(d[2]);
    const quint16 val  = quint16(quint8(d[3])) | (quint16(quint8(d[4])) << 8);
    const quint8 result = quint8(d[5]);

    const auto it = m_pending.constFind(seq);
    if (it != m_pending.constEnd()) {
        const int ms = int((m_clock.nsecsElapsed() - it.value()) / 1000000);
        m_pending.erase(it);
        if (m_rttMs != ms) {
            m_rttMs = ms;
            emit rttChanged();
        }
    }

    if (result != 0) {
        logLine(QString("参数%1 被拒绝（code=%2）").arg(field).arg(result));
        refresh();
        return;
    }

    bool changed = false;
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
    default:
        break;
    }
    if (changed)
        emit paramsChanged();

    if (!m_connected)
        logLine(QString("收到参数应答，设备在线（RTT %1 ms）").arg(m_rttMs));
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
            emit axesChanged();
        } else if (magic == MAGIC_HB && d.size() >= 16) {
            const uchar *p = reinterpret_cast<const uchar *>(d.constData());
            m_mode = p[11];
            m_railMv = qFromLittleEndian<quint16>(p + 8);
            emit paramsChanged();
            const char ack[2] = { char(MAGIC_ACK), 0x01 };
            m_sock.writeDatagram(ack, 2, from, fromPort);
            if (!m_connected)
                logLine("收到心跳，链路已建立");
            setConnected(true, QString("已连接 · RTT %1 ms").arg(qMax(0, m_rttMs)));
        } else if (magic == MAGIC_RSP && d.size() >= 8) {
            handleAckRsp(d);
        }
    }
}

void UdpClient::onPoll()
{
    if (!m_running)
        return;

    const qint64 now = m_clock.nsecsElapsed();
    const bool alive = m_lastRxNs > 0 && (now - m_lastRxNs) < 1500000000LL;
    if (!alive) {
        setConnected(false, "等待设备…检查是否连上 DWGC-AP");
    }

    // 每秒一问：既做保活（让固件持续记住手机 IP），也刷新 RTT。
    sendReq(0, F_FWVER, 0);

    // 每 5 秒把参数全部对一遍，防止云端/串口改过后界面显示旧值。
    static int tick = 0;
    if (++tick % 5 == 0)
        refresh();
}