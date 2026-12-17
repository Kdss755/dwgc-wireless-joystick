// ============================================================
// 无线体感游戏摇杆系统 —— 上位机 v0.6
//
// 三种数据源，同一套解析与绘图：
//   1) UDP 4210   —— 板子实跑（16 字节定长报文）
//   2) CSV 回放    —— 读固件串口/RTT 导出的 CSV，按 20ms/行重放
//   3) 演示模式    —— 无硬件时合成正弦+噪声，先把界面与统计跑通
//
// 五条通道分开画（LX/LY/RX/RY 量程 ±2100，T 量程 ±1100 双向），避免量纲混在一起。
// 统计栏给出：包数、丢包率、数据到达率、间隔抖动 σ、界面重绘率。
//
// v0.6（2026-12-17，补齐任务书对照缺口）：
//   ① 实时显示补齐：按键 A/B/C 状态、采样周期、四轴+扳机归一化值/满量程比例；
//      CSV 回放兼容固件 9 列格式（归一化值）。
//   ② 右侧新增「按键映射/宏」页：三只物理键可重映射到逻辑键或宏；宏支持
//      “A+B@80;WAIT@50;C@60” 语法；支持多套配置切换与 JSON 导入/导出。
//      说明：本版映射/宏在 PC 端执行与显示；终端 HID 侧的重映射协议需固件后续接入。
//   ③ 新增「档案与参数」页：通过固件 0xA8/0xA9 协议读/写死区、输出模式、档案切换。
//   ④ 新增「辅助诊断」页：对最近 600 帧统计端点利用率、零输出率，结合心跳的
//      漂移/低电标志给出简单修正建议。
//
// v0.5：统计栏新增「重绘 xx Hz」——与数据到达率分开显示。
// v0.4 起本程序要回 ack：每收到一个心跳（magic 0xA6）就回 2 字节 {0xA7,0x01}。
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
#include <QFormLayout>
#include <QGroupBox>
#include <QTabWidget>
#include <QListWidget>
#include <QLineEdit>
#include <QSpinBox>
#include <QTextEdit>
#include <QFont>
#include <QDateTime>
#include <QVector>
#include <QElapsedTimer>
#include <QHostAddress>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <QCoreApplication>
#include <QDir>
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

// 参数请求/应答（固件 0xA8/0xA9，8 B 定长）
// 请求：magic seq cmd field valL valH rsv rsv    cmd 0=读 1=写
// 应答：magic seq field valL valH result rsv rsv  result 0=OK 1=无字段 2=越界 3=空档案
static const quint8 ACK_MAGIC = 0xA7;
static const quint8 PARAM_REQ_MAGIC = 0xA8;
static const quint8 PARAM_RSP_MAGIC = 0xA9;

// 逻辑键位（8 bit）
static const char *kLogicalNames[8] = {"A", "B", "C", "X", "Y", "LB", "RB", "START"};

static int logicalBit(const QString &name) {
    const QString n = name.trimmed().toUpper();
    for (int i = 0; i < 8; ++i)
        if (n == QLatin1String(kLogicalNames[i])) return i;
    return -1;
}

static QString maskToNames(quint8 mask) {
    QStringList out;
    for (int i = 0; i < 8; ++i)
        if (mask & (quint8(1) << i)) out << QLatin1String(kLogicalNames[i]);
    return out.isEmpty() ? QStringLiteral("—") : out.join('+');
}

// ---------------- 数据点 ----------------
struct Sample {
    int x = 0;
    int y = 0;
    int x2 = 0;
    int y2 = 0;
    int t = 0;
    quint16 seq = 0;
    quint8 buttons = 0;
    bool hasRaw = false;      // 预留：当前固件未上送原始 mV
    double rx = 0, ry = 0, rx2 = 0, ry2 = 0, rt = 0;
    double ts = 0;            // 相对起点的毫秒
};

struct MacroStep {
    quint8 mask = 0;
    int durMs = 80;
};

struct MacroDef {
    QString name;
    QString text;       // 例：A+B@80;WAIT@50;C@60
};

struct HostConfig {
    QString name;
    QString map[3];     // 物理 A/B/C -> 逻辑键名 / NONE / MACRO:<name>
    QVector<MacroDef> macros;
};

// 解析宏文本：分号或箭头分段；每段 `按键+按键@时长ms`，WAIT/W/等待表示延时。
static bool parseMacro(const QString &text, QVector<MacroStep> &out, QString *err = nullptr) {
    out.clear();
    QString norm = text;
    norm.replace("->", ";");
    norm.replace("→", ";");
    norm.replace("，", ";");
    const QStringList segs = norm.split(';', Qt::SkipEmptyParts);
    for (QString seg : segs) {
        seg = seg.trimmed();
        if (seg.isEmpty()) continue;
        QString btnPart = seg;
        int dur = 80;
        int at = seg.indexOf('@');
        if (at < 0) at = seg.indexOf(' ');
        if (at > 0) {
            bool ok = false;
            int d = seg.mid(at + 1).trimmed().toInt(&ok);
            if (ok) dur = d;
            btnPart = seg.left(at).trimmed();
        }
        if (btnPart.compare("WAIT", Qt::CaseInsensitive) == 0 ||
            btnPart.compare("W", Qt::CaseInsensitive) == 0 || btnPart == "等待") {
            if (dur <= 0) dur = 50;
            out.push_back({0, qBound(1, dur, 5000)});
            continue;
        }
        quint8 mask = 0;
        const QStringList keys = btnPart.split('+', Qt::SkipEmptyParts);
        for (QString k : keys) {
            k = k.trimmed();
            const int b = logicalBit(k);
            if (b < 0) {
                if (err) *err = QStringLiteral("未知按键：") + k;
                out.clear();
                return false;
            }
            mask |= quint8(1u << b);
        }
        if (mask == 0) continue;
        if (dur <= 0) dur = 50;
        out.push_back({mask, qBound(1, dur, 5000)});
    }
    if (out.isEmpty() && err) *err = QStringLiteral("宏内容为空");
    return !out.isEmpty();
}

// ---------------- 五条通道的绘图区 ----------------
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
        setWindowTitle("DWGC 体感摇杆 —— 上位机 v0.6");
        resize(1280, 800);

        plot = new TracePlot(this);

        combo = new QComboBox;
        combo->addItems({"UDP 4210（实机）", "CSV 回放（固件 9 列）", "演示模式（无硬件）"});

        auto *openBtn = new QPushButton("选择 CSV…");
        auto *clearBtn = new QPushButton("清空曲线");

        statLabel = new QLabel("等待数据…");
        statLabel->setStyleSheet("color:#cfd6e4;font-family:Consolas,monospace;font-size:12px");
        statLabel->setWordWrap(true);

        linkLabel = new QLabel("链路 等待心跳…");
        linkLabel->setStyleSheet("font-family:Consolas,monospace;font-size:12px;color:#8a94a6");

        numLabel = new QLabel("LX 0  LY 0  RX 0  RY 0  T 0");
        QFont nf = numLabel->font();
        nf.setPointSize(16);
        nf.setBold(true);
        numLabel->setFont(nf);
        numLabel->setStyleSheet("font-family:Consolas,monospace;color:#4da3ff");

        normLabel = new QLabel("归一化值 / 原始值：等待数据…");
        normLabel->setStyleSheet("font-family:Consolas,monospace;font-size:11px;color:#8a94a6");
        normLabel->setWordWrap(true);

        buttonLabel = new QLabel("物理按键 A ○  B ○  C ○    逻辑输出 —");
        buttonLabel->setStyleSheet("font-family:Consolas,monospace;font-size:12px;color:#cfd6e4");
        buttonLabel->setWordWrap(true);

        periodLabel = new QLabel("采样周期：等待数据…");
        periodLabel->setStyleSheet("font-family:Consolas,monospace;font-size:11px;color:#8a94a6");

        auto *bar = new QHBoxLayout;
        bar->addWidget(new QLabel("数据源"));
        bar->addWidget(combo);
        bar->addWidget(openBtn);
        bar->addWidget(clearBtn);
        bar->addStretch(1);

        auto *left = new QVBoxLayout;
        left->addWidget(numLabel);
        left->addWidget(normLabel);
        left->addWidget(buttonLabel);
        left->addWidget(periodLabel);
        left->addWidget(plot, 1);
        left->addWidget(linkLabel);
        left->addWidget(statLabel);

        tabs = new QTabWidget(this);
        tabs->setMinimumWidth(390);
        tabs->setMaximumWidth(430);
        tabs->addTab(buildMappingTab(), "按键映射/宏");
        tabs->addTab(buildDeviceTab(), "档案与参数");
        tabs->addTab(buildDiagTab(), "辅助诊断");

        auto *body = new QHBoxLayout;
        body->addLayout(left, 1);
        body->addWidget(tabs, 0);

        auto *lay = new QVBoxLayout(this);
        lay->addLayout(bar);
        lay->addLayout(body, 1);

        connect(combo, &QComboBox::currentIndexChanged, this, [this](int i) { switchSource(i); });
        connect(openBtn, &QPushButton::clicked, this, [this] { chooseCsv(); });
        connect(clearBtn, &QPushButton::clicked, this, [this] { reset(); });

        sock.bind(QHostAddress::AnyIPv4, 4210);
        connect(&sock, &QUdpSocket::readyRead, this, [this] { drainUdp(); });

        demoTimer.setInterval(20);   // 50Hz
        connect(&demoTimer, &QTimer::timeout, this, [this] { tickDemo(); });

        csvTimer.setInterval(20);
        connect(&csvTimer, &QTimer::timeout, this, [this] { tickCsv(); });

        // 宏/逻辑输出定时刷新（无新样本时也要让宏步骤按时间推进）
        macroTimer.setInterval(15);
        connect(&macroTimer, &QTimer::timeout, this, [this] { refreshLogicalOutputs(); });
        macroTimer.start();

        linkTimer.setInterval(250);
        connect(&linkTimer, &QTimer::timeout, this, [this] { tickLink(); });
        linkTimer.start();

        // v0.5（M20）：每秒折算一次界面真正的重绘率。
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

        loadDefaultConfigs();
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

    void setSourceForTest(int idx) { if (idx >= 0 && idx < combo->count()) combo->setCurrentIndex(idx); }
    void setTabForTest(int idx) { if (idx >= 0 && idx < tabs->count()) tabs->setCurrentIndex(idx); }

private:
    // ================= 右侧页面：按键映射 / 宏 =================
    QWidget *buildMappingTab() {
        auto *w = new QWidget;
        auto *v = new QVBoxLayout(w);

        auto *cfgBox = new QGroupBox("配置方案（保存 / 导入导出 / 切换）");
        auto *cfgLay = new QHBoxLayout(cfgBox);
        cfgCombo = new QComboBox;
        cfgCombo->setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Fixed);
        auto *copyBtn = new QPushButton("复制");
        auto *impBtn = new QPushButton("导入");
        auto *expBtn = new QPushButton("导出");
        cfgLay->addWidget(cfgCombo, 1);
        cfgLay->addWidget(copyBtn);
        cfgLay->addWidget(impBtn);
        cfgLay->addWidget(expBtn);
        v->addWidget(cfgBox);

        cfgStatusLabel = new QLabel("配置文件：默认四套方案（可导出为 JSON）");
        cfgStatusLabel->setStyleSheet("color:#8a94a6;font-size:11px");
        cfgStatusLabel->setWordWrap(true);
        v->addWidget(cfgStatusLabel);

        auto *mapBox = new QGroupBox("物理按键重映射");
        auto *mapForm = new QFormLayout(mapBox);
        for (int i = 0; i < 3; ++i) {
            mapCombo[i] = new QComboBox;
            mapForm->addRow(QString("物理按键 %1").arg(QLatin1Char('A' + i)), mapCombo[i]);
        }
        v->addWidget(mapBox);

        auto *macroBox = new QGroupBox("组合宏（物理键映射到「宏：名称」后按下触发）");
        auto *mv = new QVBoxLayout(macroBox);
        macroList = new QListWidget;
        macroList->setMaximumHeight(110);
        mv->addWidget(macroList);
        auto *form = new QFormLayout;
        macroNameEdit = new QLineEdit;
        macroNameEdit->setPlaceholderText("宏名称，如 连招1");
        macroStepsEdit = new QLineEdit;
        macroStepsEdit->setPlaceholderText("A+B@80;WAIT@50;C@60");
        form->addRow("名称", macroNameEdit);
        form->addRow("步骤", macroStepsEdit);
        mv->addLayout(form);
        auto *btns = new QHBoxLayout;
        auto *saveMacroBtn = new QPushButton("添加/更新");
        auto *delMacroBtn = new QPushButton("删除");
        btns->addWidget(saveMacroBtn);
        btns->addWidget(delMacroBtn);
        btns->addStretch(1);
        mv->addLayout(btns);
        macroStatusLabel = new QLabel("宏状态：空闲");
        macroStatusLabel->setStyleSheet("font-family:Consolas,monospace;font-size:11px;color:#8a94a6");
        macroStatusLabel->setWordWrap(true);
        mv->addWidget(macroStatusLabel);
        v->addWidget(macroBox);

        auto *hint = new QLabel("语法：按键+按键@按住毫秒；WAIT@毫秒 为等待。\n"
                                "本版映射/宏在 PC 端执行并实时显示；终端 HID 重映射需固件侧后续接入。");
        hint->setStyleSheet("color:#526981;font-size:10px");
        hint->setWordWrap(true);
        v->addWidget(hint);
        v->addStretch(1);

        connect(cfgCombo, &QComboBox::currentIndexChanged, this, [this](int idx) {
            if (updatingUi || idx < 0 || idx >= configs.size()) return;
            activeCfg = idx;
            applyCfgToUi();
            cfgStatusLabel->setText(QString("当前方案：%1（共 %2 套）").arg(configs[activeCfg].name).arg(configs.size()));
        });
        connect(copyBtn, &QPushButton::clicked, this, [this] {
            HostConfig c = configs[activeCfg];
            c.name = QString("方案%1").arg(configs.size() + 1);
            configs.append(c);
            refreshCfgCombo();
            cfgCombo->setCurrentIndex(configs.size() - 1);
            cfgStatusLabel->setText(QString("已复制为：%1").arg(c.name));
        });
        connect(impBtn, &QPushButton::clicked, this, [this] { importJson(); });
        connect(expBtn, &QPushButton::clicked, this, [this] { exportJson(); });

        for (int i = 0; i < 3; ++i) {
            connect(mapCombo[i], &QComboBox::currentIndexChanged, this, [this, i](int) {
                if (updatingUi || activeCfg < 0 || activeCfg >= configs.size()) return;
                configs[activeCfg].map[i] = mapCombo[i]->currentData().toString();
            });
        }
        connect(macroList, &QListWidget::currentRowChanged, this, [this](int row) {
            if (updatingUi || activeCfg < 0 || activeCfg >= configs.size()) return;
            if (row < 0 || row >= configs[activeCfg].macros.size()) {
                macroNameEdit->clear();
                macroStepsEdit->clear();
                return;
            }
            macroNameEdit->setText(configs[activeCfg].macros[row].name);
            macroStepsEdit->setText(configs[activeCfg].macros[row].text);
        });
        connect(saveMacroBtn, &QPushButton::clicked, this, [this] {
            if (activeCfg < 0 || activeCfg >= configs.size()) return;
            const QString name = macroNameEdit->text().trimmed();
            const QString text = macroStepsEdit->text().trimmed();
            if (name.isEmpty() || text.isEmpty()) {
                macroStatusLabel->setText("宏名称和步骤都不能为空");
                return;
            }
            QVector<MacroStep> steps;
            QString err;
            if (!parseMacro(text, steps, &err)) {
                macroStatusLabel->setText("宏语法错误：" + err);
                return;
            }
            auto &ms = configs[activeCfg].macros;
            int idx = -1;
            for (int i = 0; i < ms.size(); ++i)
                if (ms[i].name == name) { idx = i; break; }
            if (idx < 0) { ms.push_back({name, text}); idx = ms.size() - 1; }
            else ms[idx].text = text;
            refreshMacroList();
            macroList->setCurrentRow(idx);
            rebuildMapCombos();
            macroStatusLabel->setText(QString("已保存宏「%1」（%2 步）").arg(name).arg(steps.size()));
        });
        connect(delMacroBtn, &QPushButton::clicked, this, [this] {
            if (activeCfg < 0 || activeCfg >= configs.size()) return;
            const int row = macroList->currentRow();
            auto &ms = configs[activeCfg].macros;
            if (row < 0 || row >= ms.size()) return;
            const QString name = ms[row].name;
            ms.remove(row);
            refreshMacroList();
            rebuildMapCombos();
            macroStatusLabel->setText(QString("已删除宏「%1」").arg(name));
        });
        return w;
    }

    // ================= 右侧页面：档案与终端参数 =================
    QWidget *buildDeviceTab() {
        auto *w = new QWidget;
        auto *v = new QVBoxLayout(w);

        auto *box = new QGroupBox("终端参数（UDP 0xA8/0xA9，默认设备 192.168.4.1:4210）");
        auto *form = new QFormLayout(box);
        devProfileCombo = new QComboBox;
        devProfileCombo->addItem("1 竞速", 1);
        devProfileCombo->addItem("2 精准", 2);
        devProfileCombo->addItem("3 格斗", 3);
        devProfileCombo->addItem("4 自定义", 4);
        devDzSpin = new QSpinBox;
        devDzSpin->setRange(10, 400);
        devDzSpin->setSuffix(" mV");
        devDzSpin->setValue(75);
        devModeCombo = new QComboBox;
        devModeCombo->addItem("0 双模（BOTH）", 0);
        devModeCombo->addItem("1 仅 HID", 1);
        devModeCombo->addItem("2 仅 UDP+CSV", 2);
        form->addRow("当前档案", devProfileCombo);
        form->addRow("摇杆死区", devDzSpin);
        form->addRow("输出模式", devModeCombo);
        v->addWidget(box);

        auto *row1 = new QHBoxLayout;
        devReadBtn = new QPushButton("读取设备参数");
        devProfileBtn = new QPushButton("切换档案");
        row1->addWidget(devReadBtn);
        row1->addWidget(devProfileBtn);
        v->addLayout(row1);
        auto *row2 = new QHBoxLayout;
        devApplyBtn = new QPushButton("下发死区 / 模式");
        row2->addWidget(devApplyBtn);
        row2->addStretch(1);
        v->addLayout(row2);

        paramStatusLabel = new QLabel("尚未与终端通信");
        paramStatusLabel->setWordWrap(true);
        paramStatusLabel->setStyleSheet("font-family:Consolas,monospace;font-size:11px;color:#8a94a6");
        v->addWidget(paramStatusLabel);

        auto *tip = new QLabel("注意：电脑需连 DWGC-AP（上位机 IP 192.168.4.2）。\n"
                               "写入死区/模式会写当前档案槽并落 NVS；读回值以终端 0xA9 应答为准。");
        tip->setWordWrap(true);
        tip->setStyleSheet("color:#526981;font-size:10px");
        v->addWidget(tip);
        v->addStretch(1);

        connect(devReadBtn, &QPushButton::clicked, this, [this] {
            sendParamReq(0, 1, 0);
            sendParamReq(0, 2, 0);
            sendParamReq(0, 3, 0);
            sendParamReq(0, 4, 0);
            sendParamReq(0, 6, 0);
        });
        connect(devProfileBtn, &QPushButton::clicked, this, [this] {
            sendParamReq(1, 4, quint16(devProfileCombo->currentData().toInt()));
        });
        connect(devApplyBtn, &QPushButton::clicked, this, [this] {
            sendParamReq(1, 1, quint16(devDzSpin->value()));
            sendParamReq(1, 2, quint16(devModeCombo->currentData().toInt()));
        });
        return w;
    }

    // ================= 右侧页面：辅助诊断 =================
    QWidget *buildDiagTab() {
        auto *w = new QWidget;
        auto *v = new QVBoxLayout(w);
        diagText = new QTextEdit;
        diagText->setReadOnly(true);
        diagText->setStyleSheet("font-family:Consolas,monospace;font-size:11px;color:#cfd6e4;background:#12161d");
        diagText->setPlainText("等待数据…");
        v->addWidget(diagText, 1);
        return w;
    }

    // ================= 配置管理 =================
    void loadDefaultConfigs() {
        configs.clear();
        HostConfig c1;
        c1.name = "方案1 默认直通";
        c1.map[0] = "A"; c1.map[1] = "B"; c1.map[2] = "C";
        c1.macros.push_back({"AB连招", "A+B@80;WAIT@50;C@70"});
        configs.push_back(c1);

        HostConfig c2;
        c2.name = "方案2 射击";
        c2.map[0] = "X"; c2.map[1] = "A"; c2.map[2] = "Y";
        c2.macros.push_back({"换弹宏", "A+B@60;WAIT@40;C@80"});
        configs.push_back(c2);

        HostConfig c3;
        c3.name = "方案3 格斗";
        c3.map[0] = "A"; c3.map[1] = "B"; c3.map[2] = "MACRO:连招1";
        c3.macros.push_back({"连招1", "A+B@80;WAIT@40;C@60"});
        configs.push_back(c3);

        HostConfig c4;
        c4.name = "方案4 自定义";
        c4.map[0] = "A"; c4.map[1] = "B"; c4.map[2] = "C";
        configs.push_back(c4);

        activeCfg = 0;
        refreshCfgCombo();
        applyCfgToUi();
    }

    void refreshCfgCombo() {
        updatingUi = true;
        cfgCombo->clear();
        for (const HostConfig &c : configs) cfgCombo->addItem(c.name);
        cfgCombo->setCurrentIndex(activeCfg);
        updatingUi = false;
    }

    void refreshMacroList() {
        updatingUi = true;
        const int keep = macroList->currentRow();
        macroList->clear();
        if (activeCfg >= 0 && activeCfg < configs.size())
            for (const MacroDef &m : configs[activeCfg].macros) macroList->addItem(m.name);
        if (keep >= 0 && keep < macroList->count()) macroList->setCurrentRow(keep);
        updatingUi = false;
    }

    void rebuildMapCombos() {
        updatingUi = true;
        for (int i = 0; i < 3; ++i) {
            const QString cur = (activeCfg >= 0 && activeCfg < configs.size())
                                    ? configs[activeCfg].map[i] : QString("A");
            mapCombo[i]->clear();
            for (int b = 0; b < 8; ++b) {
                const QString name = QLatin1String(kLogicalNames[b]);
                mapCombo[i]->addItem(QString("逻辑 %1").arg(name), name);
            }
            mapCombo[i]->addItem("无（屏蔽）", "NONE");
            if (activeCfg >= 0 && activeCfg < configs.size()) {
                for (const MacroDef &m : configs[activeCfg].macros)
                    mapCombo[i]->addItem(QString("宏：%1").arg(m.name), "MACRO:" + m.name);
            }
            int idx = mapCombo[i]->findData(cur);
            if (idx < 0) idx = 0;
            mapCombo[i]->setCurrentIndex(idx);
            configs[activeCfg].map[i] = mapCombo[i]->currentData().toString();
        }
        updatingUi = false;
    }

    void applyCfgToUi() {
        if (activeCfg < 0 || activeCfg >= configs.size()) return;
        updatingUi = true;
        macroList->clear();
        for (const MacroDef &m : configs[activeCfg].macros) macroList->addItem(m.name);
        macroNameEdit->clear();
        macroStepsEdit->clear();
        updatingUi = false;
        rebuildMapCombos();
        macroStatusLabel->setText("宏状态：空闲");
        macroActive = false;
        lastPhys = 0;
        refreshLogicalOutputs();
    }

    void exportJson() {
        const QString path = QFileDialog::getSaveFileName(this, "导出上位机配置",
                                                          QDir(QCoreApplication::applicationDirPath()).filePath("dwgc_host_config.json"),
                                                          "JSON (*.json);;所有文件(*)");
        if (path.isEmpty()) return;
        QJsonArray arr;
        for (const HostConfig &c : configs) {
            QJsonObject o;
            o["name"] = c.name;
            o["mapA"] = c.map[0];
            o["mapB"] = c.map[1];
            o["mapC"] = c.map[2];
            QJsonArray ma;
            for (const MacroDef &m : c.macros) {
                QJsonObject mo;
                mo["name"] = m.name;
                mo["steps"] = m.text;
                ma.append(mo);
            }
            o["macros"] = ma;
            arr.append(o);
        }
        QJsonObject root;
        root["version"] = 1;
        root["active"] = activeCfg;
        root["configs"] = arr;
        QFile f(path);
        if (!f.open(QIODevice::WriteOnly | QIODevice::Truncate)) {
            cfgStatusLabel->setText("导出失败：" + path);
            return;
        }
        f.write(QJsonDocument(root).toJson(QJsonDocument::Indented));
        f.close();
        cfgStatusLabel->setText("已导出：" + path);
    }

    void importJson() {
        const QString path = QFileDialog::getOpenFileName(this, "导入上位机配置", QString(),
                                                          "JSON (*.json);;所有文件(*)");
        if (path.isEmpty()) return;
        QFile f(path);
        if (!f.open(QIODevice::ReadOnly)) {
            cfgStatusLabel->setText("导入失败：无法打开 " + path);
            return;
        }
        QJsonDocument doc = QJsonDocument::fromJson(f.readAll());
        f.close();
        if (!doc.isObject()) {
            cfgStatusLabel->setText("导入失败：JSON 格式不正确");
            return;
        }
        const QJsonObject root = doc.object();
        const QJsonArray arr = root.value("configs").toArray();
        QVector<HostConfig> loaded;
        for (const QJsonValue &v : arr) {
            const QJsonObject o = v.toObject();
            HostConfig c;
            c.name = o.value("name").toString();
            if (c.name.isEmpty()) c.name = QString("方案%1").arg(loaded.size() + 1);
            c.map[0] = o.value("mapA").toString("A");
            c.map[1] = o.value("mapB").toString("B");
            c.map[2] = o.value("mapC").toString("C");
            for (const QJsonValue &mv : o.value("macros").toArray()) {
                const QJsonObject mo = mv.toObject();
                MacroDef m;
                m.name = mo.value("name").toString();
                m.text = mo.value("steps").toString();
                if (!m.name.isEmpty() && !m.text.isEmpty()) c.macros.push_back(m);
            }
            loaded.push_back(c);
        }
        if (loaded.isEmpty()) {
            cfgStatusLabel->setText("导入失败：configs 为空");
            return;
        }
        configs = loaded;
        activeCfg = qBound(0, root.value("active").toInt(0), configs.size() - 1);
        refreshCfgCombo();
        applyCfgToUi();
        cfgStatusLabel->setText(QString("已导入 %1 套方案：%2").arg(configs.size()).arg(path));
    }

    // ================= 终端参数 UDP 0xA8 =================
    void sendParamReq(quint8 cmd, quint8 field, quint16 val) {
        ++paramSeq;
        if (paramSeq == 0) paramSeq = 1;
        quint8 b[8] = {PARAM_REQ_MAGIC, paramSeq, cmd, field,
                       quint8(val & 0xFF), quint8(val >> 8), 0, 0};
        sock.writeDatagram(reinterpret_cast<const char *>(b), 8,
                           QHostAddress("192.168.4.1"), 4210);
        paramPending = true;
        paramPendingSeq = paramSeq;
        paramPendingMs = clock.elapsed();
        if (cmd == 1)
            paramStatusLabel->setText(QString("→ 写 field=%1 val=%2，等待终端应答…").arg(field).arg(val));
        else
            paramStatusLabel->setText(QString("→ 读 field=%1，等待终端应答…").arg(field));
    }

    void handleParamRsp(const QByteArray &buf) {
        if (buf.size() < 8) return;
        const quint8 *d = reinterpret_cast<const quint8 *>(buf.constData());
        const quint8 seq = d[1], field = d[2], res = d[5];
        const quint16 val = quint16(d[3]) | (quint16(d[4]) << 8);
        const QString rs = res == 0 ? "OK" : res == 1 ? "字段不存在" : res == 2 ? "值越界" : res == 3 ? "档案为空" : "未知结果";
        if (res == 0) {
            if (field == 1) {
                devDzSpin->blockSignals(true);
                devDzSpin->setValue(qBound(10, int(val), 400));
                devDzSpin->blockSignals(false);
            } else if (field == 2 && val <= 2) {
                int idx = devModeCombo->findData(int(val));
                if (idx >= 0) devModeCombo->setCurrentIndex(idx);
            } else if (field == 4 && val >= 1 && val <= 4) {
                int idx = devProfileCombo->findData(int(val));
                if (idx >= 0) devProfileCombo->setCurrentIndex(idx);
            } else if (field == 3) {
                devRailMv = val;
            } else if (field == 6) {
                devFwVer = val;
            }
        }
        QString extra;
        if (field == 3) extra = QString("  轨压 %1 mV").arg(val);
        if (field == 6) extra = QString("  固件 v%1.%2.%3").arg(val / 100).arg((val / 10) % 10).arg(val % 10);
        paramStatusLabel->setText(QString("← seq=%1 field=%2 val=%3 result=%4%5%6")
                                      .arg(seq).arg(field).arg(val).arg(rs).arg(extra)
                                      .arg(seq == paramPendingSeq ? "  ✓" : ""));
        if (seq == paramPendingSeq) paramPending = false;
    }

    // ================= 实时输入显示 / 按键映射 / 宏 =================
    void updateRealtimeLabels(const Sample &s) {
        numLabel->setText(QString("LX %1  LY %2  RX %3  RY %4  T %5")
                              .arg(s.x, 5).arg(s.y, 5).arg(s.x2, 5).arg(s.y2, 5).arg(s.t, 4));
        const double px = 100.0 * s.x / 2000.0, py = 100.0 * s.y / 2000.0;
        const double px2 = 100.0 * s.x2 / 2000.0, py2 = 100.0 * s.y2 / 2000.0;
        const double pt = 100.0 * s.t / 1000.0;
        QString txt = QString("归一化 ±2000/±1000：LX %1  LY %2  RX %3  RY %4  T %5\n"
                              "满量程占比：LX %6%  LY %7%  RX %8%  RY %9%  T %10%")
                          .arg(s.x).arg(s.y).arg(s.x2).arg(s.y2).arg(s.t)
                          .arg(px, 0, 'f', 1).arg(py, 0, 'f', 1)
                          .arg(px2, 0, 'f', 1).arg(py2, 0, 'f', 1)
                          .arg(pt, 0, 'f', 1);
        txt += "\n原始 mV：固件 UDP/CSV 当前仅上送归一化值（±2000/±1000）";
        normLabel->setText(txt);
        updatePhysicalButtons(s.buttons);
    }

    void updatePhysicalButtons(quint8 phys) {
        const quint8 rising = phys & ~lastPhys;
        for (int i = 0; i < 3; ++i) {
            if (rising & (quint8(1) << i)) {
                const QString code = (activeCfg >= 0 && activeCfg < configs.size())
                                         ? configs[activeCfg].map[i] : QString();
                if (code.startsWith("MACRO:")) startMacro(code.mid(6));
            }
        }
        lastPhys = phys;
        refreshLogicalOutputs();
    }

    void startMacro(const QString &name) {
        if (activeCfg < 0 || activeCfg >= configs.size()) return;
        const MacroDef *def = nullptr;
        for (const MacroDef &m : configs[activeCfg].macros)
            if (m.name == name) { def = &m; break; }
        if (!def) { macroStatusLabel->setText("找不到宏：" + name); return; }
        QVector<MacroStep> steps;
        QString err;
        if (!parseMacro(def->text, steps, &err)) {
            macroStatusLabel->setText("宏语法错误：" + err);
            return;
        }
        macroRun = steps;
        macroStartMs = clock.elapsed();
        macroTotalMs = 0;
        for (const MacroStep &s : macroRun) macroTotalMs += s.durMs;
        macroActive = true;
        macroRunName = name;
        macroStatusLabel->setText(QString("运行：%1（%2 ms）").arg(name).arg(macroTotalMs));
        refreshLogicalOutputs();
    }

    quint8 macroMaskNow() {
        if (!macroActive) return 0;
        const qint64 t = clock.elapsed() - macroStartMs;
        qint64 acc = 0;
        for (const MacroStep &s : macroRun) {
            acc += s.durMs;
            if (t < acc) return s.mask;
        }
        macroActive = false;
        macroStatusLabel->setText(QString("宏「%1」完成").arg(macroRunName));
        return 0;
    }

    void refreshLogicalOutputs() {
        quint8 mask = 0;
        if (activeCfg >= 0 && activeCfg < configs.size()) {
            for (int i = 0; i < 3; ++i) {
                if (!(lastPhys & (quint8(1) << i))) continue;
                const QString code = configs[activeCfg].map[i];
                if (code == "NONE" || code.startsWith("MACRO:")) continue;
                const int b = logicalBit(code);
                if (b >= 0) mask |= quint8(1u << b);
            }
        }
        mask |= macroMaskNow();
        if (mask != lastLogicalMask || lastPhys != lastShownPhys) {
            lastLogicalMask = mask;
            lastShownPhys = lastPhys;
            QString phys;
            for (int i = 0; i < 3; ++i) {
                const bool on = lastPhys & (quint8(1) << i);
                const QString col = on ? "#ffb340" : "#526981";
                phys += QString("<span style='color:%1'>%2 %3</span>&nbsp;&nbsp;")
                            .arg(col).arg(QLatin1Char('A' + i)).arg(on ? "●" : "○");
            }
            buttonLabel->setText(QString("物理按键  %1   逻辑输出  %2")
                                     .arg(phys, maskToNames(mask)));
        }
        if (macroActive && !lastPhys) {
            // 宏运行期间每拍刷新状态文字（剩余时间）
            const qint64 t = clock.elapsed() - macroStartMs;
            macroStatusLabel->setText(QString("运行：%1（%2 / %3 ms）")
                                          .arg(macroRunName).arg(qMin<qint64>(qMax<qint64>(0, t), qint64(macroTotalMs))).arg(macroTotalMs));
        }
    }

    // ================= 辅助诊断 =================
    void updateDiagnostics() {
        if (!diagText) return;
        if (diagBuf.isEmpty()) {
            diagText->setPlainText("等待数据…");
            return;
        }
        const int n = diagBuf.size();
        struct Stat { const char *name; double mn; double mx; int zero; double full; };
        Stat st[5] = {{"LX", 1e9, -1e9, 0, 2000}, {"LY", 1e9, -1e9, 0, 2000},
                      {"RX", 1e9, -1e9, 0, 2000}, {"RY", 1e9, -1e9, 0, 2000},
                      {"T", 1e9, -1e9, 0, 1000}};
        for (const Sample &s : diagBuf) {
            const int vals[5] = {s.x, s.y, s.x2, s.y2, s.t};
            for (int i = 0; i < 5; ++i) {
                st[i].mn = std::min(st[i].mn, double(vals[i]));
                st[i].mx = std::max(st[i].mx, double(vals[i]));
                if (std::abs(vals[i]) <= 2) st[i].zero++;
            }
        }
        QString out = QString("辅助诊断（最近 %1 帧，%2）\n")
                          .arg(n).arg(QDateTime::currentDateTime().toString("HH:mm:ss"));
        out += "轴    最小     最大    端点利用率   零输出率\n";
        QStringList suggestions;
        if (haveHb && clock.elapsed() - lastHbMs > 300)
            suggestions << "链路心跳超时（>300 ms）：检查 DWGC-AP 连接或设备供电。";
        if (hbDrift)
            suggestions << "设备心跳报告漂移告警（静置 60 s 中位偏移超阈值）：建议执行一键校准（串口 c）并确认上电静止。";
        if (hbLow)
            suggestions << "设备报告供电轨欠压：检查 USB/移动电源供电。";
        for (int i = 0; i < 5; ++i) {
            const double util = std::max(std::fabs(st[i].mn), std::fabs(st[i].mx)) / st[i].full;
            const double zeroPct = 100.0 * st[i].zero / n;
            out += QString("%1  %2  %3  %4%  %5%\n")
                       .arg(st[i].name, -4)
                       .arg(st[i].mn, 7, 'f', 0)
                       .arg(st[i].mx, 7, 'f', 0)
                       .arg(util * 100.0, 8, 'f', 1)
                       .arg(zeroPct, 6, 'f', 1);
            if (n >= 50 && util < 0.85 && std::max(std::fabs(st[i].mn), std::fabs(st[i].mx)) > 0.15 * st[i].full)
                suggestions << QString("%1 端点利用率仅 %2%：未覆盖满量程，检查机械行程或重新标定极值（串口 c）。")
                                   .arg(st[i].name).arg(util * 100.0, 0, 'f', 1);
            if (n >= 50 && zeroPct > 70.0 && util > 0.30 && util < 0.95)
                suggestions << QString("%1 零输出率 %2% 偏高且未用满端点：可能死区偏大或行程未校准。")
                                   .arg(st[i].name).arg(zeroPct, 0, 'f', 1);
        }
        if (suggestions.isEmpty()) suggestions << "未发现明显异常（非线性/单侧行程不足需结合阶梯标定数据判断）。";
        out += "\n建议：\n";
        for (const QString &s : suggestions) out += "• " + s + "\n";
        diagText->setPlainText(out);
    }

    // ================= 原有逻辑 =================
    void reset() {
        plot->clear();
        total = lost = 0;
        haveLast = false;
        lastTick = 0;
        intervals.clear();
        diagBuf.clear();
        haveHb = false; hbCount = 0; hbSeq = 0; hbRail = 0; hbClients = 0;
        hbLow = hbDrift = false; hbMode = 0; hbUptime = 0;
        lastPhys = 0; lastShownPhys = 0; lastLogicalMask = 0;
        macroActive = false;
        lastCsvTus = -1;
        samplePeriodMs = 0.0;
        statLabel->setText("等待数据…");
        numLabel->setText("LX 0  LY 0  RX 0  RY 0  T 0");
        normLabel->setText("归一化值 / 原始值：等待数据…");
        periodLabel->setText("采样周期：等待数据…");
        if (diagText) diagText->setPlainText("等待数据…");
        refreshLogicalOutputs();
    }

    void switchSource(int idx) {
        demoTimer.stop();
        csvTimer.stop();
        reset();
        src = idx;
        if (idx == 2) {            // 演示模式
            demoTimer.start();
            periodLabel->setText("采样周期：演示模式（20 ms/帧）");
        }
        if (idx == 1) {
            statLabel->setText("选择 CSV 后开始回放（固件 9 列：t_us,x,y,x2,y2,trig,btn,vbat,seq，归一化值）");
        }
        if (idx == 0) {
            periodLabel->setText("采样周期：5.0 ms（固件固定 200 Hz；数据到达率见下方）");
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

    // ---- UDP：16 字节报文，magic 0xA5=数据、0xA6=心跳（回 ack）、0xA9=参数应答 ----
    void drainUdp() {
        while (sock.hasPendingDatagrams()) {
            const QNetworkDatagram dg = sock.receiveDatagram();
            const QByteArray buf = dg.data();
            const QHostAddress from = dg.senderAddress();
            const quint16 fromPort = dg.senderPort();
            if (buf.size() < 2) continue;

            const quint8 magic = quint8(buf.constData()[0]);
            if (magic == PARAM_RSP_MAGIC) {
                handleParamRsp(buf);
                continue;
            }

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
        if (src == 0) {
            if (!haveHb) {
                linkLabel->setText("链路 等待心跳…");
                linkLabel->setStyleSheet("font-family:Consolas,monospace;font-size:12px;color:#8a94a6");
            } else {
                const qint64 age = clock.elapsed() - lastHbMs;
                if (age > 300) {
                    linkLabel->setText(QString("链路 断链 %1 ms（心跳停）  已发 ack %2")
                                           .arg(age).arg(hbCount));
                    linkLabel->setStyleSheet("font-family:Consolas,monospace;font-size:12px;color:#ff6b6b");
                } else {
                    linkLabel->setText(QString("链路 正常  心跳 %1  供电 %2.%3 V%4  mode=%5%6  ack 已回 %7")
                                           .arg(hbSeq)
                                           .arg(hbRail / 1000)
                                           .arg((hbRail % 1000) / 10, 2, 10, QLatin1Char('0'))
                                           .arg(hbLow ? " LOW!" : "")
                                           .arg(hbMode)
                                           .arg(hbDrift ? "  DRIFT!" : "")
                                           .arg(hbCount));
                    linkLabel->setStyleSheet("font-family:Consolas,monospace;font-size:12px;color:#3ddc97");
                }
            }
            if (paramPending && clock.elapsed() - paramPendingMs > 800) {
                paramPending = false;
                paramStatusLabel->setText("终端无应答：确认电脑已连 DWGC-AP（192.168.4.2）且设备在线");
            }
        } else {
            linkLabel->setText("链路 —（非 UDP 源）");
            linkLabel->setStyleSheet("font-family:Consolas,monospace;font-size:12px;color:#8a94a6");
        }
        updateDiagnostics();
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
        s.buttons = (std::sin(t * 1.7) > 0.92) ? quint8(1) : quint8(0);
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
            const qint64 first = f[0].toLongLong(&ok);
            // 固件 9 列格式：t_us,x,y,x2,y2,trig,btn,vbat,seq（v0.9.x 实测输出归一化值）
            if (f.size() >= 9 && ok && first > 100000) {
                s.hasRaw = false;
                s.x = f[1].toInt(); s.y = f[2].toInt();
                s.x2 = f[3].toInt(); s.y2 = f[4].toInt(); s.t = f[5].toInt();
                s.buttons = quint8(f[6].toUInt());
                s.seq = quint16(f[8].toUInt());
                if (lastCsvTus >= 0 && first > lastCsvTus) {
                    samplePeriodMs = double(first - lastCsvTus) / 1000.0;
                    periodLabel->setText(QString("采样周期：%1 ms（CSV t_us 差值，日志半速 50Hz）").arg(samplePeriodMs, 0, 'f', 2));
                }
                lastCsvTus = first;
                s.ts = double(clock.elapsed());
                accept(s);
                return;
            }
            // 旧 6 列格式：seq,x,y,x2,y2,trig（已归一化）
            s.seq = quint16(f[0].toInt(&ok)); if (!ok) continue;
            s.x = f[1].toInt(); s.y = f[2].toInt();
            s.x2 = f[3].toInt(); s.y2 = f[4].toInt(); s.t = f[5].toInt();
            s.ts = double(clock.elapsed());
            accept(s);
            return;
        }
    }

    // ---- 统一入口：统计 + 绘图 + 实时标签 + 诊断缓存 ----
    void accept(const Sample &s) {
        plot->push(s);
        ++total;
        diagBuf.push_back(s);
        if (diagBuf.size() > 600) diagBuf.remove(0, diagBuf.size() - 600);

        double now = s.ts;
        if (lastTick > 0) intervals.push_back(now - lastTick);
        lastTick = now;
        if (intervals.size() > 200) intervals.remove(0, intervals.size() - 200);

        updateRealtimeLabels(s);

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
    QTabWidget *tabs{};
    QComboBox *combo{};
    QLabel *statLabel{};
    QLabel *numLabel{};
    QLabel *normLabel{};
    QLabel *buttonLabel{};
    QLabel *periodLabel{};
    QLabel *linkLabel{};
    QUdpSocket sock;
    QTimer demoTimer, csvTimer, linkTimer, paintTimer, macroTimer;
    double paintRate = 0.0;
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
    QVector<Sample> diagBuf;
    qint64 lastCsvTus = -1;
    double samplePeriodMs = 0.0;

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

    // 配置 / 映射 / 宏
    QComboBox *cfgCombo{};
    QLabel *cfgStatusLabel{};
    QComboBox *mapCombo[3]{};
    QListWidget *macroList{};
    QLineEdit *macroNameEdit{};
    QLineEdit *macroStepsEdit{};
    QLabel *macroStatusLabel{};
    QVector<HostConfig> configs;
    int activeCfg = 0;
    bool updatingUi = false;
    quint8 lastPhys = 0, lastShownPhys = 0, lastLogicalMask = 0;
    bool macroActive = false;
    QString macroRunName;
    QVector<MacroStep> macroRun;
    qint64 macroStartMs = 0;
    int macroTotalMs = 0;

    // 终端参数页
    QComboBox *devProfileCombo{};
    QSpinBox *devDzSpin{};
    QComboBox *devModeCombo{};
    QPushButton *devReadBtn{};
    QPushButton *devProfileBtn{};
    QPushButton *devApplyBtn{};
    QLabel *paramStatusLabel{};
    quint8 paramSeq = 0, paramPendingSeq = 0;
    bool paramPending = false;
    qint64 paramPendingMs = 0;
    quint16 devRailMv = 0, devFwVer = 0;

    // 诊断页
    QTextEdit *diagText{};
};

int main(int argc, char **argv) {
    QApplication app(argc, argv);
    HostWindow w;
    QString csvPath, shotPath;
    bool demoMode = false;
    int tabIdx = -1;
    for (int i = 1; i < argc; ++i) {
        const QString a = QString::fromLocal8Bit(argv[i]);
        if (a == "--shot" && i + 1 < argc) {
            shotPath = QString::fromLocal8Bit(argv[++i]);
        } else if (a == "--demo") {
            demoMode = true;
        } else if (a == "--tab" && i + 1 < argc) {
            tabIdx = QString::fromLocal8Bit(argv[++i]).toInt();
        } else if (csvPath.isEmpty()) {
            csvPath = a;
        }
    }
    if (!csvPath.isEmpty()) w.openCsv(csvPath);
    if (demoMode) w.setSourceForTest(2);
    if (tabIdx >= 0) w.setTabForTest(tabIdx);
    w.show();

    // 自检用：DWGC_Host.exe --shot out.png 会在 3 秒后截图并退出
    if (!shotPath.isEmpty()) {
        QTimer::singleShot(3000, &w, [&w, shotPath] {
            w.grab().save(shotPath);
            QApplication::quit();
        });
    }
    return app.exec();
}