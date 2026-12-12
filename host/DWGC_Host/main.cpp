// ============================================================
// 无线体感游戏摇杆系统 —— 上位机 v0.5
//
// 三种数据源，同一套解析与绘图：
//   1) UDP 4210   —— 板子实跑（16 字节定长报文）
//   2) CSV 回放    —— 读固件串口/RTT 导出的 CSV，按 20ms/行重放
//   3) 演示模式    —— 无硬件时合成正弦+噪声，先把界面与统计跑通
//
// 五条通道分开画（LX/LY/RX/RY 量程 ±2100，T 量程 ±1100 双向），避免量纲混在一起。
// 统计栏给出：包数、丢包率、数据到达率、间隔抖动 σ。
//
// v0.5（2026-12-12 夜，为补测 M20 上位机刷新率）：
//   统计栏新增「重绘 xx Hz」——原来那个「刷新率」其实是**数据到达率**（1000/平均间隔），
//   不等于界面真正重绘的次数，M20（≥60 fps）要的是后者。现在由 TracePlot 自己在
//   paintEvent 里计数，每秒折算一次，两者分开显示，不再混为一谈。
//
// v0.4 起本程序要回 ack：每收到一个心跳（magic 0xA6）就回 2 字节 {0xA7,0x01}。
// 固件靠它做 300 ms 级断线判定（方案书 M15）—— AP 的 station 表要等 inactivity
// 超时才更新，判不出这么短的断线，只能由上位机主动证明"我还在"。
// ============================================================
#include <QApplication>
#include <QWidget>
#include <QUdpSocket>
#include <QNetworkDatagram>
#include <QTimer>
#include <QPainter>
#include <QPainterPath>
#include <QFile>
#include <QFileDialog>
#include <QPushButton>
#include <QComboBox>
#include <QLabel>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QFont>
#include <QDateTime>
#include <QVector>
#include <QElapsedTimer>
#include <QHostAddress>
#include <cmath>
#include <cstring>

#pragma pack(push, 1)
struct Packet {
    quint8  magic;      // 0xA5
    quint8  id;
    quint16 seq;
    qint16  x;          // 左摇杆 X，±2000
    qint16  y;          // 左摇杆 Y
    qint16  x2;         // 右摇杆 X
    qint16  y2;         // 右摇杆 Y
    qint16  trig;       // -1000~+1000，中位 0（前推正、回拉负）
    quint8  buttons;
    quint8  vbat;       // 0.1V
};
#pragma pack(pop)
static_assert(sizeof(Packet) == 16, "报文必须 16 字节，与固件一致");

// 心跳帧（固件每 100 ms 一发，magic 0xA6）。本端收到就回 ack，让固件能判链路。
#pragma pack(push, 1)
struct Heartbeat {
    quint8  magic;      // 0xA6
    quint8  id;
    quint16 seq;
    quint32 uptime_ms;
    quint16 rail_mv;
    quint8  bat_low;
    quint8  mode;       // 0=BOTH 1=HID 2=UDP
    quint8  clients;
    quint8  drift;
    quint8  flags;
    quint8  rsv;
};
#pragma pack(pop)
static_assert(sizeof(Heartbeat) == 16, "心跳帧必须 16 字节，与固件一致");

// ack：2 字节。magic 0xA7 + 版本号。做到最小是为了 10 Hz 下几乎不占带宽，
// 也避免上位机自己发的包被自己的 drainUdp 当成数据帧。
static const quint8 ACK_MAGIC = 0xA7;

// ---------------- 数据点 ----------------
struct Sample {
    int x = 0;
    int y = 0;
    int x2 = 0;
    int y2 = 0;
    int t = 0;
    quint16 seq = 0;
    quint8 buttons = 0;
    double ts = 0;      // 相对起点的毫秒
};

// ---------------- 三条通道的绘图区 ----------------
class TracePlot : public QWidget {
public:
    quint64 paintCount = 0;   // v0.5：paintEvent 累计次数，M20 判「界面刷新率」用
    explicit TracePlot(QWidget *parent = nullptr) : QWidget(parent) {
        setMinimumHeight(320);
        setAutoFillBackground(true);
    }

    // 窗口长度（秒），决定横轴刻度密度
    void setWindowSec(double s) { winSec = s; update(); }

    void push(const Sample &s) {
        buf.push_back(s);
        if (buf.size() > maxPoints) buf.remove(0, buf.size() - maxPoints);
        update();
    }

    void clear() { buf.clear(); update(); }

    void setMaxPoints(int n) { maxPoints = n; if (buf.size() > n) buf.remove(0, buf.size() - n); }

protected:
    void paintEvent(QPaintEvent *) override {
        ++paintCount;   // v0.5：M20 用，界面真正重绘的次数（不等于数据到达次数）
        QPainter p(this);
        p.setRenderHint(QPainter::Antialiasing, true);
        p.fillRect(rect(), QColor("#12161d"));

        const int labelW = 56;
        const int laneGap = 10;
        const int laneH = (height() - laneGap * 6) / 5;
        const double now = buf.isEmpty() ? 0.0 : buf.last().ts;

        drawLane(p, 0, laneH, labelW, "LX", QColor("#4da3ff"), -2100, 2100, now,
                 [](const Sample &s) { return s.x; });
        drawLane(p, laneH + laneGap, laneH, labelW, "LY", QColor("#3ddc97"), -2100, 2100, now,
                 [](const Sample &s) { return s.y; });
        drawLane(p, (laneH + laneGap) * 2, laneH, labelW, "RX", QColor("#a78bfa"), -2100, 2100, now,
                 [](const Sample &s) { return s.x2; });
        drawLane(p, (laneH + laneGap) * 3, laneH, labelW, "RY", QColor("#22d3ee"), -2100, 2100, now,
                 [](const Sample &s) { return s.y2; });
        // T 通道双向：前推 +1000、回拉 −1000，中位 0；纵轴按 ±1100 留边
        drawLane(p, (laneH + laneGap) * 4, laneH, labelW, "T", QColor("#ffb340"), -1100, 1100, now,
                 [](const Sample &s) { return s.t; });
    }

private:
    template <typename F>
    void drawLane(QPainter &p, int top, int h, int labelW, const QString &name,
                  const QColor &color, double vmin, double vmax, double now, F pick) {
        QRectF area(labelW, top + 6, width() - labelW - 12, h - 12);

        // 底色与网格
        p.fillRect(area, QColor("#1a1f28"));
        p.setPen(QColor("#2b3340"));
        for (int i = 0; i <= 4; ++i) {
            double y = area.top() + area.height() * i / 4.0;
            p.drawLine(QPointF(area.left(), y), QPointF(area.right(), y));
        }
        // 每秒一条竖线
        for (double sec = 0; sec <= winSec + 0.001; sec += 1.0) {
            double x = area.right() - area.width() * sec / winSec;
            if (x >= area.left()) p.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()));
        }

        // 通道名与量程
        p.setPen(QColor("#8a94a6"));
        QFont f = p.font();
        f.setPointSize(9);
        p.setFont(f);
        p.drawText(QRectF(4, top + 6, labelW - 6, 18), Qt::AlignLeft, name);
        p.drawText(QRectF(4, top + 24, labelW - 6, 16), Qt::AlignLeft,
                   QString::number(int(vmax)));

        if (buf.size() < 2) {
            p.setPen(QColor("#5a6474"));
            p.drawText(area, Qt::AlignCenter, "等待数据…");
            return;
        }

        // 折线：横轴按时间窗映射，超出窗口的点直接裁掉
        // 注意时间单位：ts / dt 都是毫秒，窗口是秒，必须换算后再比较
        const double winMs = winSec * 1000.0;
        QPolygonF poly;
        poly.reserve(buf.size());
        for (const Sample &s : buf) {
            double dt = now - s.ts;
            if (dt > winMs) continue;
            double x = area.right() - area.width() * dt / winMs;
            double v = pick(s);
            double r = (v - vmin) / (vmax - vmin);
            if (r < 0) r = 0;
            if (r > 1) r = 1;
            double y = area.bottom() - area.height() * r;
            poly.append(QPointF(x, y));
        }
        if (poly.size() < 2) return;

        p.setPen(QPen(color, 1.8));
        p.drawPolyline(poly);

        // 当前值标在右端
        int v = pick(buf.last());
        p.setPen(color);
        f.setPointSize(10);
        f.setBold(true);
        p.setFont(f);
        p.drawText(area.adjusted(0, 0, -6, 0), Qt::AlignRight | Qt::AlignTop, QString::number(v));
    }

    QVector<Sample> buf;
    int maxPoints = 900;      // 10s × 50Hz 留一点余量
    double winSec = 10.0;
};

// ---------------- 主窗口 ----------------
class HostWindow : public QWidget {
public:
    explicit HostWindow(QWidget *parent = nullptr) : QWidget(parent) {
        setWindowTitle("DWGC 体感摇杆 —— 上位机 v0.4");
        resize(1000, 720);

        plot = new TracePlot(this);

        combo = new QComboBox;
        combo->addItems({"UDP 4210（实机）", "CSV 回放", "演示模式（无硬件）"});

        auto *openBtn = new QPushButton("选择 CSV…");
        auto *clearBtn = new QPushButton("清空曲线");

        statLabel = new QLabel("等待数据…");
        statLabel->setStyleSheet("color:#cfd6e4;font-family:Consolas,monospace;font-size:12px");
        statLabel->setWordWrap(true);

        linkLabel = new QLabel("链路 等待心跳…");
        linkLabel->setStyleSheet("font-family:Consolas,monospace;font-size:12px;color:#8a94a6");

        numLabel = new QLabel("X 0    Y 0    T 0");
        QFont nf = numLabel->font();
        nf.setPointSize(20);
        nf.setBold(true);
        numLabel->setFont(nf);
        numLabel->setStyleSheet("font-family:Consolas,monospace;color:#4da3ff");

        auto *bar = new QHBoxLayout;
        bar->addWidget(new QLabel("数据源"));
        bar->addWidget(combo);
        bar->addWidget(openBtn);
        bar->addWidget(clearBtn);
        bar->addStretch(1);

        auto *lay = new QVBoxLayout(this);
        lay->addLayout(bar);
        lay->addWidget(numLabel);
        lay->addWidget(plot, 1);
        lay->addWidget(linkLabel);
        lay->addWidget(statLabel);

        connect(combo, &QComboBox::currentIndexChanged, this, [this](int i) { switchSource(i); });
        connect(openBtn, &QPushButton::clicked, this, [this] { chooseCsv(); });
        connect(clearBtn, &QPushButton::clicked, this, [this] { reset(); });

        sock.bind(QHostAddress::AnyIPv4, 4210);
        connect(&sock, &QUdpSocket::readyRead, this, [this] { drainUdp(); });

        demoTimer.setInterval(20);   // 50Hz
        connect(&demoTimer, &QTimer::timeout, this, [this] { tickDemo(); });

        csvTimer.setInterval(20);
        connect(&csvTimer, &QTimer::timeout, this, [this] { tickCsv(); });

        linkTimer.setInterval(250);
        connect(&linkTimer, &QTimer::timeout, this, [this] { tickLink(); });
        linkTimer.start();

        // v0.5（M20）：每秒折算一次界面真正的重绘率。
        // 注意与 accept() 里的「到达率」区分：那个是 1000/平均帧间隔，受丢包影响。
        paintTimer.setInterval(1000);
        connect(&paintTimer, &QTimer::timeout, this, [this] {
            qint64 nowMs = clock.elapsed();
            quint64 n = plot->paintCount;
            if (paintLastMs > 0 && nowMs > paintLastMs) {
                paintRate = double(n - lastPaintCount) * 1000.0 / double(nowMs - paintLastMs);
            }
            lastPaintCount = n;
            paintLastMs = nowMs;
            // 每秒把瞬时值也打到标准输出，便于脚本抓（无 GUI 时也能取）
            if (paintRate > 0)
                printf("paint %.1f Hz\n", paintRate);
            fflush(stdout);
        });
        paintTimer.start();

        clock.start();
        switchSource(0);
    }

    // 供命令行直接打开 CSV（便于批量复现/自检）
    void openCsv(const QString &path) {
        csvFile.close();
        csvFile.setFileName(path);
        if (!csvFile.open(QIODevice::ReadOnly | QIODevice::Text)) {
            statLabel->setText("打开失败：" + path);
            return;
        }
        combo->setCurrentIndex(1);
        reset();
        statLabel->setText("回放中：" + path);
        csvTimer.start();
    }

private:
    void reset() {
        plot->clear();
        total = lost = 0;
        haveLast = false;
        lastTick = 0;
        intervals.clear();
        haveHb = false; hbCount = 0; hbSeq = 0; hbRail = 0; hbClients = 0;
        hbLow = hbDrift = false; hbMode = 0; hbUptime = 0;
        statLabel->setText("等待数据…");
        numLabel->setText("X 0    Y 0    T 0");
    }

    void switchSource(int idx) {
        demoTimer.stop();
        csvTimer.stop();
        reset();
        src = idx;
        if (idx == 2) {            // 演示模式
            demoTimer.start();
        }
        if (idx == 1) {
            statLabel->setText("选择 CSV 后开始回放（列顺序：seq,x,y,trig,...）");
        }
    }

    void chooseCsv() {
        QString path = QFileDialog::getOpenFileName(this, "选择 CSV", QString(), "CSV (*.csv);;所有文件(*)");
        if (path.isEmpty()) return;
        csvFile.close();
        csvFile.setFileName(path);
        if (!csvFile.open(QIODevice::ReadOnly | QIODevice::Text)) {
            statLabel->setText("打开失败：" + path);
            return;
        }
        combo->setCurrentIndex(1);
        reset();
        statLabel->setText("回放中：" + path);
        csvTimer.start();
    }

    // ---- UDP：16 字节报文，magic 0xA5=数据、0xA6=心跳（回 ack）----
    void drainUdp() {
        while (sock.hasPendingDatagrams()) {
            // 用 receiveDatagram：它连同发送方地址一起返回，回 ack 需要这个。
            // （readDatagram + pendingDatagramSenderAddress 在 Qt 里不存在该方法）
            const QNetworkDatagram dg = sock.receiveDatagram();
            const QByteArray buf = dg.data();
            const QHostAddress from = dg.senderAddress();
            const quint16 fromPort = dg.senderPort();
            if (buf.size() < 2) continue;

            const quint8 magic = quint8(buf.constData()[0]);

            // —— 心跳：立刻回 ack（任务书 1(4)，方案书 M15 ≤300 ms 断线判定的前提）——
            if (magic == 0xA6) {
                if (buf.size() >= int(sizeof(Heartbeat))) {
                    Heartbeat h{};
                    std::memcpy(&h, buf.constData(), sizeof(Heartbeat));
                    hbSeq   = h.seq;
                    hbUptime = h.uptime_ms;
                    hbRail  = h.rail_mv;
                    hbLow   = h.bat_low != 0;
                    hbMode  = h.mode;
                    hbDrift = h.drift != 0;
                    hbClients = h.clients;
                }
                const quint8 ack[2] = { ACK_MAGIC, 0x01 };
                sock.writeDatagram(reinterpret_cast<const char *>(ack), 2, from, fromPort);
                ++hbCount;
                lastHbMs   = clock.elapsed();
                haveHb     = true;
                continue;
            }

            if (magic != 0xA5 || buf.size() < int(sizeof(Packet))) continue;

            Packet p{};
            std::memcpy(&p, buf.constData(), sizeof(Packet));

            if (haveLast) {
                quint16 gap = quint16(p.seq - lastSeq);
                if (gap > 1 && gap < 1000) lost += gap - 1;
            }
            lastSeq = p.seq;
            haveLast = true;

            Sample s;
            s.x = p.x; s.y = p.y; s.x2 = p.x2; s.y2 = p.y2; s.t = p.trig;
            s.seq = p.seq; s.buttons = p.buttons;
            s.ts = double(clock.elapsed());
            accept(s);
        }
    }

    // ---- 链路状态栏：250 ms 刷一次，判据与固件一致（心跳超 300 ms 即断）----
    void tickLink() {
        if (src != 0) { linkLabel->setText("链路 —（非 UDP 源）"); return; }
        if (!haveHb) { linkLabel->setText("链路 等待心跳…"); return; }
        const qint64 age = clock.elapsed() - lastHbMs;
        if (age > 300) {
            linkLabel->setText(QString("链路 断链 %1 ms（心跳停）  已发 ack %2")
                                   .arg(age).arg(hbCount));
            linkLabel->setStyleSheet("font-family:Consolas,monospace;font-size:12px;color:#ff6b6b");
        } else {
            linkLabel->setText(QString("链路 正常  心跳 %1  供电 %2.%3 V%4  mode=%5  ack 已回 %6")
                                   .arg(hbSeq)
                                   .arg(hbRail / 1000)
                                   .arg((hbRail % 1000) / 10, 2, 10, QLatin1Char('0'))
                                   .arg(hbLow ? " LOW!" : "")
                                   .arg(hbMode)
                                   .arg(hbCount));
            linkLabel->setStyleSheet("font-family:Consolas,monospace;font-size:12px;color:#3ddc97");
        }
    }

    // ---- 演示：正弦 + 噪声，观察绘图与统计是否正常 ----
    void tickDemo() {
        double t = clock.elapsed() / 1000.0;
        Sample s;
        s.seq = quint16(++demoSeq);
        s.x = int(1800 * std::sin(t * 2.0)) + int((std::rand() % 40) - 20);
        s.y = int(1200 * std::cos(t * 3.0)) + int((std::rand() % 40) - 20);
        s.x2 = int(1500 * std::cos(t * 1.6)) + int((std::rand() % 40) - 20);
        s.y2 = int(1000 * std::sin(t * 2.4)) + int((std::rand() % 40) - 20);
        s.t = int((std::sin(t * 1.0 - 1.2) * 0.5 + 0.5) * 1000);
        s.ts = double(clock.elapsed());
        accept(s);
    }

    // ---- CSV 回放：每 20ms 取一行 ----
    void tickCsv() {
        if (!csvFile.isOpen()) return;
        for (int guard = 0; guard < 5; ++guard) {   // 跳过表头/空行
            if (csvFile.atEnd()) { csvTimer.stop(); statLabel->setText("回放结束。"); return; }
            QString line = QString::fromUtf8(csvFile.readLine()).trimmed();
            if (line.isEmpty() || line.startsWith('#')) continue;

            QStringList f = line.split(',');
            if (f.size() < 6) continue;
            bool ok = false;
            Sample s;
            s.seq = quint16(f[0].toInt(&ok)); if (!ok) continue;
            s.x = f[1].toInt(); s.y = f[2].toInt();
            s.x2 = f[3].toInt(); s.y2 = f[4].toInt(); s.t = f[5].toInt();
            s.ts = double(clock.elapsed());
            accept(s);
            return;
        }
    }

    // ---- 统一入口：统计 + 绘图 ----
    void accept(const Sample &s) {
        plot->push(s);
        ++total;

        double now = s.ts;
        if (lastTick > 0) intervals.push_back(now - lastTick);
        lastTick = now;
        if (intervals.size() > 200) intervals.remove(0, intervals.size() - 200);

        numLabel->setText(QString("LX %1  LY %2  RX %3  RY %4  T %5")
                              .arg(s.x, 5).arg(s.y, 5).arg(s.x2, 5).arg(s.y2, 5).arg(s.t, 4));

        if (total % 25 == 0 || total < 5) {
            double mean = 0, sd = 0;
            if (!intervals.isEmpty()) {
                for (double d : intervals) mean += d;
                mean /= intervals.size();
                for (double d : intervals) sd += (d - mean) * (d - mean);
                sd = std::sqrt(sd / intervals.size());
            }
            double rate = mean > 0 ? 1000.0 / mean : 0.0;
            statLabel->setText(QString("包数 %1    丢包 %2（%3）    到达率 %4 Hz    重绘 %7 Hz    间隔 %5 ms    抖动 σ %6 ms")
                                   .arg(total).arg(lost)
                                   .arg(total + lost > 0 ? QString::number(100.0 * lost / (total + lost), 'f', 2) + "%" : "-")
                                   .arg(rate, 0, 'f', 1)
                                   .arg(mean, 0, 'f', 1)
                                   .arg(sd, 0, 'f', 2)
                                   .arg(paintRate, 0, 'f', 1));
        }
    }

    TracePlot *plot{};
    QComboBox *combo{};
    QLabel *statLabel{};
    QLabel *numLabel{};
    QLabel *linkLabel{};
    QUdpSocket sock;
    QTimer demoTimer, csvTimer, linkTimer, paintTimer;
    double paintRate = 0.0;          // v0.5：界面重绘率（Hz），M20 判据 ≥60
    quint64 lastPaintCount = 0;
    qint64 paintLastMs = 0;
    QFile csvFile;
    QElapsedTimer clock;

    int src = 0;
    quint64 total = 0, lost = 0;
    quint16 lastSeq = 0;
    quint32 demoSeq = 0;
    bool haveLast = false;
    double lastTick = 0;
    QVector<double> intervals;

    // 心跳/ack 状态（链路判定用）
    bool      haveHb   = false;
    qint64    lastHbMs = 0;
    quint64   hbCount  = 0;
    quint16   hbSeq    = 0;
    quint32   hbUptime = 0;
    quint16   hbRail   = 0;
    quint8    hbMode   = 0;
    quint8    hbClients = 0;
    bool      hbLow    = false;
    bool      hbDrift  = false;
};

int main(int argc, char **argv) {
    QApplication app(argc, argv);
    HostWindow w;
    if (argc > 1) w.openCsv(QString::fromLocal8Bit(argv[1]));
    w.show();

    // 自检用：DWGC_Host.exe xxx.csv --shot out.png 会在 3 秒后截图并退出
    if (argc > 3 && QString::fromLatin1(argv[3]) == "--shot") {
        QString out = QString::fromLocal8Bit(argv[4]);
        QTimer::singleShot(3000, &w, [&w, out] {
            w.grab().save(out);
            QApplication::quit();
        });
    }
    return app.exec();
}
