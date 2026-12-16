#include "mainwindow.h"
#include "settingsdialog.h"
#include "trendchart.h"

#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QGridLayout>
#include <QLabel>
#include <QPushButton>
#include <QCheckBox>
#include <QDoubleSpinBox>
#include <QLineEdit>
#include <QTextEdit>
#include <QTextDocument>
#include <QScrollArea>
#include <QGroupBox>
#include <QFrame>
#include <QTimer>
#include <QSettings>
#include <QDateTime>
#include <QTime>
#include <QSignalBlocker>
#include <QStringList>
#include <QProgressBar>
#include <QWheelEvent>
#include <QtMath>

namespace {

/** 温度/湿度的小标题 */
QLabel *makeCaption(const QString &text)
{
    auto *l = new QLabel(text);
    l->setStyleSheet(QStringLiteral("color:#8FA3BF; font-size:9.5pt;"));
    return l;
}

/** 数值框不吃滚轮：页面上下滑动时避免误改预警/损失阈值 */
class NoWheelSpinBox : public QDoubleSpinBox
{
public:
    explicit NoWheelSpinBox(QWidget *parent = nullptr) : QDoubleSpinBox(parent) {}
protected:
    void wheelEvent(QWheelEvent *e) override { e->ignore(); }   // 交给滚动区处理
};

/** 阈值用的数字框 */
QDoubleSpinBox *makeSpin(double lo, double hi, double val, const QString &suffix)
{
    auto *s = new NoWheelSpinBox;
    s->setRange(lo, hi);
    s->setDecimals(1);
    s->setSingleStep(0.5);
    s->setValue(val);
    s->setSuffix(suffix);
    s->setMinimumHeight(44);
    s->setMinimumWidth(78);
    s->setMaximumWidth(116);
    return s;
}

/** 火情等级的中文名，日志和横幅共用 */
QString levelName(FireLevel lv)
{
    switch (lv) {
    case FireLevel::Gone: return QStringLiteral("放弃（不值得挽救）");
    case FireLevel::Fire: return QStringLiteral("火警");
    case FireLevel::Warn: return QStringLiteral("烟雾预警");
    default:              return QStringLiteral("安全");
    }
}

} // namespace

MainWindow::MainWindow(QWidget *parent)
    : QMainWindow(parent)
{
    buildUi();
    applyTheme();
    loadSettings();

    // ---- 网络客户端 ----
    m_client = new OneNetClient(this);
    m_client->setConfig(m_cfg);
    connect(m_client, &OneNetClient::readingsReady,  this, &MainWindow::onReadings);
    connect(m_client, &OneNetClient::deviceStatusReady, this, &MainWindow::onDeviceStatus);
    connect(m_client, &OneNetClient::errorOccurred,  this, &MainWindow::onClientError);
    connect(m_client, &OneNetClient::switchSent,     this, &MainWindow::onSwitchSent);
    connect(m_client, &OneNetClient::commandSent,    this, &MainWindow::onCommandSent);
    connect(m_client, &OneNetClient::busyChanged,    this, &MainWindow::onBusyChanged);

    // ---- 轮询 ----
    m_pollTimer = new QTimer(this);
    connect(m_pollTimer, &QTimer::timeout, this, &MainWindow::onPoll);
    m_pollTimer->start(qMax(1, m_cfg.pollSeconds) * 1000);

    // ---- 报警闪烁（纯界面，不打网络）----
    m_blinkTimer = new QTimer(this);
    m_blinkTimer->setInterval(560);
    connect(m_blinkTimer, &QTimer::timeout, this, &MainWindow::onAlarmBlink);

    // ---- 闪烁联动（真的往云端写，节奏放慢到 1.2 秒）----
    m_linkTimer = new QTimer(this);
    m_linkTimer->setInterval(1200);
    connect(m_linkTimer, &QTimer::timeout, this, &MainWindow::onLinkBlink);

    // ---- 设备在线状态：15 秒查一次，别和 5 秒读数抢请求 ----
    m_statusTimer = new QTimer(this);
    m_statusTimer->setInterval(15000);
    connect(m_statusTimer, &QTimer::timeout, this, [this]() { m_client->fetchDeviceStatus(); });
    m_statusTimer->start();

    // 界面按钮
    connect(m_btnRefresh,  &QPushButton::clicked, this, &MainWindow::onPoll);
    connect(m_btnSettings, &QPushButton::clicked, this, &MainWindow::onSettings);
    connect(m_btnLed,      &QPushButton::clicked, this, &MainWindow::onToggleLed);
    connect(m_btnBuzzer,   &QPushButton::clicked, this, &MainWindow::onToggleBuzzer);
    connect(m_btnSend,     &QPushButton::clicked, this, &MainWindow::onSendCommand);
    connect(m_cmdEdit,     &QLineEdit::returnPressed, this, &MainWindow::onSendCommand);

    // 阈值改了立刻同步到曲线虚线（判定在下一轮采样生效）
    const auto refreshThreshold = [this]() {
        m_chart->setThresholds(m_tempHigh->value(), m_humHigh->value());
    };
    connect(m_tempHigh, &QDoubleSpinBox::valueChanged, this, refreshThreshold);
    connect(m_humHigh,  &QDoubleSpinBox::valueChanged, this, refreshThreshold);

    m_chart->setThresholds(m_tempHigh->value(), m_humHigh->value());

    // ---- 姿态 / 火情判定 ----
    refreshGuardConfig();
    m_lossText->setText(QStringLiteral("0 / %1 分").arg(m_lossLimit->value(), 0, 'f', 0));
    for (auto *sp : {m_tiltLimit, m_smokeWarn, m_smokeFire, m_lossLimit})
        connect(sp, &QDoubleSpinBox::valueChanged, this, &MainWindow::onSafetyThresholdChanged);
    connect(m_chkAutoPower, &QCheckBox::toggled, this, &MainWindow::onSafetyThresholdChanged);
    connect(m_btnPower,     &QPushButton::toggled, this, &MainWindow::onPowerToggle);

    // 演示数据：本地 1 秒一拍，按时间轴依次演「正常 → 倾斜 → 烟雾 → 明火 → 不值得挽救」
    m_simTimer = new QTimer(this);
    m_simTimer->setInterval(1000);
    connect(m_simTimer, &QTimer::timeout, this, &MainWindow::onSimTick);
    connect(m_chkSim, &QCheckBox::toggled, this, [this](bool on) {
        m_simOn   = on;
        m_simTick = 0;
        m_guard.reset();
        m_lastGuardMs = 0;
        m_powerCut    = false;
        m_lastLossLog = false;
        m_lastLevel   = FireLevel::Safe;
        if (on) {
            m_simTimer->start();
            log(QStringLiteral("演示模式开启：本地造数据，全程不访问云端"));
        } else {
            m_simTimer->stop();
            log(QStringLiteral("演示模式关闭，回到云端真实数据"));
        }
    });

    updateControlTexts();

    log(QStringLiteral("App 启动，模式：%1")
            .arg(m_cfg.mode == ApiMode::ThingModel ? QStringLiteral("新版物模型")
                                                   : QStringLiteral("旧版数据流")));
    QTimer::singleShot(400, this, [this]() {
        m_client->fetchDeviceStatus();   // 启动先确认设备到底在不在线
        onPoll();
    });
}

MainWindow::~MainWindow() = default;

// ================================================================ 界面

void MainWindow::buildUi()
{
    setWindowTitle(QStringLiteral("OneNET 环境监控"));
    resize(400, 780);

    auto *scroll = new QScrollArea(this);
    scroll->setWidgetResizable(true);
    scroll->setFrameShape(QFrame::NoFrame);
    scroll->setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);

    auto *content = new QWidget;
    content->setObjectName(QStringLiteral("scrollContent"));

    auto *v = new QVBoxLayout(content);
    v->setContentsMargins(14, 12, 14, 18);
    v->setSpacing(12);

    // ---------- 顶栏 ----------
    auto *topRow = new QHBoxLayout;
    auto *title = new QLabel(QStringLiteral("OneNET 环境监控"), content);
    title->setStyleSheet(QStringLiteral("color:#E6EDF5; font-size:14pt; font-weight:700;"));
    m_btnSettings = new QPushButton(QStringLiteral("设置"), content);
    m_btnSettings->setMinimumHeight(40);
    m_btnSettings->setMinimumWidth(62);
    topRow->addWidget(title);
    topRow->addStretch(1);
    topRow->addWidget(m_btnSettings);
    v->addLayout(topRow);

    auto *subRow = new QHBoxLayout;
    m_statusChip = new QLabel(QStringLiteral("● 未连接"), content);
    m_statusChip->setAlignment(Qt::AlignCenter);
    m_statusChip->setMinimumHeight(28);
    m_lastUpdate = new QLabel(QStringLiteral("等待连接云端…"), content);
    m_lastUpdate->setStyleSheet(QStringLiteral("color:#6E7C8C; font-size:9pt;"));
    m_btnRefresh = new QPushButton(QStringLiteral("刷新"), content);
    m_btnRefresh->setMinimumHeight(40);
    m_btnRefresh->setMinimumWidth(62);
    subRow->addWidget(m_statusChip);
    subRow->addSpacing(8);
    subRow->addWidget(m_lastUpdate, 1);
    subRow->addWidget(m_btnRefresh);
    v->addLayout(subRow);

    // ---------- 温湿度卡片 ----------
    const auto makeCard = [content](const QString &cap, const QString &color,
                                    const QString &unit, QLabel **out) -> QFrame * {
        auto *card = new QFrame(content);
        card->setObjectName(QStringLiteral("dataCard"));
        card->setMinimumHeight(140);
        auto *lay = new QVBoxLayout(card);
        lay->setContentsMargins(16, 12, 16, 12);
        lay->setSpacing(2);

        auto *capL = new QLabel(cap, card);
        capL->setStyleSheet(QStringLiteral("color:#8FA3BF; font-size:9.5pt;"));
        auto *val = new QLabel(QStringLiteral("--"), card);
        val->setStyleSheet(QStringLiteral("color:%1; font-size:28pt; font-weight:700;").arg(color));
        auto *u = new QLabel(unit, card);
        u->setStyleSheet(QStringLiteral("color:#78889C; font-size:9pt;"));

        lay->addWidget(capL);
        lay->addWidget(val, 1);
        lay->addWidget(u);
        *out = val;
        return card;
    };

    auto *cards = new QHBoxLayout;
    cards->setSpacing(12);
    cards->addWidget(makeCard(QStringLiteral("温度"), QStringLiteral("#FF9F43"),
                              QStringLiteral("℃"), &m_tempValue), 1);
    cards->addWidget(makeCard(QStringLiteral("湿度"), QStringLiteral("#22C1C3"),
                              QStringLiteral("%RH"), &m_humValue), 1);
    v->addLayout(cards);

    // ---------- 设备姿态（6 轴分量合成倾角）----------
    auto *tiltCard = new QFrame(content);
    tiltCard->setObjectName(QStringLiteral("dataCard"));
    auto *tiltLay = new QVBoxLayout(tiltCard);
    tiltLay->setContentsMargins(16, 12, 16, 12);
    tiltLay->setSpacing(2);

    auto *tiltHead = new QHBoxLayout;
    tiltHead->setSpacing(8);
    tiltHead->addWidget(makeCaption(QStringLiteral("设备姿态 · 倾角")));
    tiltHead->addStretch(1);
    m_tiltChip = new QLabel(QStringLiteral("等待数据"), tiltCard);
    m_tiltChip->setAlignment(Qt::AlignCenter);
    m_tiltChip->setMinimumHeight(26);
    m_tiltChip->setStyleSheet(QStringLiteral(
        "background:#2A2F35; color:#B0B8C2; border-radius:10px;"
        "padding:2px 10px; font-size:9pt;"));
    tiltHead->addWidget(m_tiltChip);
    tiltLay->addLayout(tiltHead);

    auto *tiltRow = new QHBoxLayout;
    tiltRow->setSpacing(4);
    m_tiltValue = new QLabel(QStringLiteral("--"), tiltCard);
    m_tiltValue->setStyleSheet(QStringLiteral("color:#A78BFA; font-size:28pt; font-weight:700;"));
    auto *tiltUnit = new QLabel(QStringLiteral("°"), tiltCard);
    tiltUnit->setStyleSheet(QStringLiteral("color:#78889C; font-size:10pt;"));
    tiltRow->addWidget(m_tiltValue);
    tiltRow->addWidget(tiltUnit, 0, Qt::AlignBottom);
    tiltRow->addStretch(1);
    tiltLay->addLayout(tiltRow);

    m_tiltSub = new QLabel(QStringLiteral("俯仰 -- · 横滚 --"), tiltCard);
    m_tiltSub->setStyleSheet(QStringLiteral("color:#78889C; font-size:9pt;"));
    tiltLay->addWidget(m_tiltSub);
    v->addWidget(tiltCard);

    // ---------- 烟雾 / 火焰 ----------
    auto *fireCards = new QHBoxLayout;
    fireCards->setSpacing(12);
    fireCards->addWidget(makeCard(QStringLiteral("烟雾浓度"), QStringLiteral("#FF9F43"),
                                  QStringLiteral("ppm"), &m_smokeValue), 1);
    fireCards->addWidget(makeCard(QStringLiteral("火焰检测"), QStringLiteral("#FF5C6C"),
                                  QStringLiteral("0 无 · 1 有"), &m_flameValue), 1);
    v->addLayout(fireCards);

    // ---------- 火情结论 + 损失进度 ----------
    auto *fireCard = new QFrame(content);
    fireCard->setObjectName(QStringLiteral("dataCard"));
    auto *fireLay = new QVBoxLayout(fireCard);
    fireLay->setContentsMargins(16, 12, 16, 12);
    fireLay->setSpacing(8);

    m_fireBanner = new QLabel(QStringLiteral("火情监测未启用：云端尚无烟雾/火焰属性"), fireCard);
    m_fireBanner->setWordWrap(true);
    m_fireBanner->setMinimumHeight(46);
    m_fireBanner->setAlignment(Qt::AlignLeft | Qt::AlignVCenter);
    m_fireBanner->setStyleSheet(QStringLiteral(
        "color:#8FA3BF; font-size:10pt; font-weight:600;"));
    fireLay->addWidget(m_fireBanner);

    auto *lossTop = new QHBoxLayout;
    lossTop->setSpacing(8);
    lossTop->addWidget(makeCaption(QStringLiteral("设备损失累计")));
    lossTop->addStretch(1);
    m_lossText = new QLabel(QStringLiteral("0 / 100 分"), fireCard);
    m_lossText->setStyleSheet(QStringLiteral("color:#8FA3BF; font-size:9pt;"));
    lossTop->addWidget(m_lossText);
    fireLay->addLayout(lossTop);

    m_lossBar = new QProgressBar(fireCard);
    m_lossBar->setRange(0, 100);
    m_lossBar->setValue(0);
    m_lossBar->setTextVisible(false);
    m_lossBar->setMinimumHeight(10);
    m_lossBar->setMaximumHeight(10);
    fireLay->addWidget(m_lossBar);

    auto *lossHint = new QLabel(QStringLiteral(
        "安全每秒 -2 分回退 · 烟雾预警 +1 分/秒 · 火警 +5 分/秒；"
        "累计达到阈值即判定「不值得挽救」"), fireCard);
    lossHint->setWordWrap(true);
    lossHint->setStyleSheet(QStringLiteral("color:#6E7C8C; font-size:8.5pt;"));
    fireLay->addWidget(lossHint);

    v->addWidget(fireCard);

    // ---------- 预警横幅 ----------
    m_alarmBanner = new QLabel(content);
    m_alarmBanner->setWordWrap(true);
    m_alarmBanner->setAlignment(Qt::AlignCenter);
    m_alarmBanner->setMinimumHeight(54);
    m_alarmBanner->setStyleSheet(QStringLiteral(
        "background:#3A161A; color:#FF7A8A; border:1px solid #7A2A33;"
        "border-radius:12px; padding:8px; font-size:10pt; font-weight:600;"));
    m_alarmBanner->hide();
    v->addWidget(m_alarmBanner);

    // ---------- 趋势图 ----------
    m_chart = new TrendChart(content);
    v->addWidget(m_chart);

    // ---------- 预警阈值 ----------
    auto *alarmBox = new QGroupBox(QStringLiteral("预警阈值"), content);
    auto *alarmLay = new QVBoxLayout(alarmBox);
    alarmLay->setContentsMargins(12, 18, 12, 12);
    alarmLay->setSpacing(10);

    m_chkAlarmEnabled = new QCheckBox(QStringLiteral("启用预警"), alarmBox);
    m_chkAlarmEnabled->setChecked(true);
    m_chkAlarmEnabled->setMinimumHeight(38);
    alarmLay->addWidget(m_chkAlarmEnabled);

    auto *grid = new QGridLayout;
    grid->setHorizontalSpacing(6);
    grid->setVerticalSpacing(8);

    grid->addWidget(makeCaption(QStringLiteral("温度")), 0, 0);
    m_tempLow  = makeSpin(-20.0, 80.0, 5.0,  QStringLiteral("℃"));
    m_tempHigh = makeSpin(-20.0, 80.0, 35.0, QStringLiteral("℃"));
    grid->addWidget(m_tempLow, 0, 1);
    auto *tilde1 = new QLabel(QStringLiteral("~"), alarmBox);
    tilde1->setAlignment(Qt::AlignCenter);
    tilde1->setStyleSheet(QStringLiteral("color:#78889C;"));
    grid->addWidget(tilde1, 0, 2);
    grid->addWidget(m_tempHigh, 0, 3);

    grid->addWidget(makeCaption(QStringLiteral("湿度")), 1, 0);
    m_humLow  = makeSpin(0.0, 100.0, 20.0, QStringLiteral("%"));
    m_humHigh = makeSpin(0.0, 100.0, 80.0, QStringLiteral("%"));
    grid->addWidget(m_humLow, 1, 1);
    auto *tilde2 = new QLabel(QStringLiteral("~"), alarmBox);
    tilde2->setAlignment(Qt::AlignCenter);
    tilde2->setStyleSheet(QStringLiteral("color:#78889C;"));
    grid->addWidget(tilde2, 1, 2);
    grid->addWidget(m_humHigh, 1, 3);

    grid->setColumnStretch(1, 1);
    grid->setColumnStretch(3, 1);
    alarmLay->addLayout(grid);

    auto *hint = new QLabel(QStringLiteral("低于下限同样告警（温度过低 / 湿度过低）"), alarmBox);
    hint->setWordWrap(true);
    hint->setStyleSheet(QStringLiteral("color:#6E7C8C; font-size:8.5pt;"));
    alarmLay->addWidget(hint);

    m_chkAutoLink = new QCheckBox(QStringLiteral("超限自动联动 LED + 蜂鸣器"), alarmBox);
    m_chkAutoLink->setChecked(true);
    m_chkAutoLink->setMinimumHeight(38);
    alarmLay->addWidget(m_chkAutoLink);

    m_chkBlink = new QCheckBox(QStringLiteral("闪烁联动（1.2 秒翻转）"), alarmBox);
    m_chkBlink->setMinimumHeight(38);
    alarmLay->addWidget(m_chkBlink);

    v->addWidget(alarmBox);

    // ---------- 姿态与火情判定 ----------
    auto *safeBox = new QGroupBox(QStringLiteral("姿态与火情判定"), content);
    auto *safeLay = new QVBoxLayout(safeBox);
    safeLay->setContentsMargins(12, 18, 12, 12);
    safeLay->setSpacing(10);

    auto *safeGrid = new QGridLayout;
    safeGrid->setHorizontalSpacing(6);
    safeGrid->setVerticalSpacing(8);

    safeGrid->addWidget(makeCaption(QStringLiteral("倾角上限")), 0, 0);
    m_tiltLimit = makeSpin(0.0, 90.0, 30.0, QStringLiteral("°"));
    safeGrid->addWidget(m_tiltLimit, 0, 1);
    safeGrid->addWidget(makeCaption(QStringLiteral("超过即判定放置不安全")), 0, 2, 1, 2);

    safeGrid->addWidget(makeCaption(QStringLiteral("烟雾预警")), 1, 0);
    m_smokeWarn = makeSpin(0.0, 1000.0, 300.0, QStringLiteral("ppm"));
    m_smokeWarn->setSingleStep(10.0);
    m_smokeWarn->setDecimals(0);
    safeGrid->addWidget(m_smokeWarn, 1, 1);
    safeGrid->addWidget(makeCaption(QStringLiteral("超过即断电")), 1, 2, 1, 2);

    safeGrid->addWidget(makeCaption(QStringLiteral("烟雾火警")), 2, 0);
    m_smokeFire = makeSpin(0.0, 1000.0, 800.0, QStringLiteral("ppm"));
    m_smokeFire->setSingleStep(10.0);
    m_smokeFire->setDecimals(0);
    safeGrid->addWidget(m_smokeFire, 2, 1);
    safeGrid->addWidget(makeCaption(QStringLiteral("超过即判火警")), 2, 2, 1, 2);

    safeGrid->addWidget(makeCaption(QStringLiteral("损失阈值")), 3, 0);
    m_lossLimit = makeSpin(0.0, 500.0, 100.0, QStringLiteral("分"));
    m_lossLimit->setSingleStep(10.0);
    m_lossLimit->setDecimals(0);
    safeGrid->addWidget(m_lossLimit, 3, 1);
    safeGrid->addWidget(makeCaption(QStringLiteral("达到即判定不值得挽救")), 3, 2, 1, 2);

    safeGrid->setColumnStretch(1, 1);
    safeGrid->setColumnStretch(2, 2);
    safeLay->addLayout(safeGrid);

    auto *safeHint = new QLabel(QStringLiteral(
        "倾角由云端 pitch / roll 两个分量在手机端合成：arccos(cos(pitch)·cos(roll))。"
        "倾斜只提示「放置不安全」，不会断电；断电只由烟雾/火焰触发。"), safeBox);
    safeHint->setWordWrap(true);
    safeHint->setStyleSheet(QStringLiteral("color:#6E7C8C; font-size:8.5pt;"));
    safeLay->addWidget(safeHint);

    m_chkAutoPower = new QCheckBox(QStringLiteral("火情出现时自动切断设备电源"), safeBox);
    m_chkAutoPower->setChecked(true);
    m_chkAutoPower->setMinimumHeight(38);
    safeLay->addWidget(m_chkAutoPower);

    m_chkSim = new QCheckBox(QStringLiteral("演示数据（不联网，本地造数据验证判定逻辑）"), safeBox);
    m_chkSim->setMinimumHeight(38);
    safeLay->addWidget(m_chkSim);

    v->addWidget(safeBox);

    // ---------- 远程控制 ----------
    auto *ctrlBox = new QGroupBox(QStringLiteral("远程控制"), content);
    auto *ctrlLay = new QVBoxLayout(ctrlBox);
    ctrlLay->setContentsMargins(12, 18, 12, 12);
    ctrlLay->setSpacing(10);

    auto *btnRow = new QHBoxLayout;
    btnRow->setSpacing(10);
    m_btnLed = new QPushButton(QStringLiteral("LED：关"), ctrlBox);
    m_btnBuzzer = new QPushButton(QStringLiteral("蜂鸣器：关"), ctrlBox);
    for (auto *b : {m_btnLed, m_btnBuzzer}) {
        b->setCheckable(true);
        b->setObjectName(QStringLiteral("ctrlBtn"));
        b->setMinimumHeight(58);
        btnRow->addWidget(b, 1);
    }
    ctrlLay->addLayout(btnRow);

    // 设备总电源（继电器）：断电按钮，红色强调
    m_btnPower = new QPushButton(QStringLiteral("设备电源：通电"), ctrlBox);
    m_btnPower->setCheckable(true);
    m_btnPower->setChecked(true);
    m_btnPower->setObjectName(QStringLiteral("powerBtn"));
    m_btnPower->setMinimumHeight(52);
    ctrlLay->addWidget(m_btnPower);

    auto *cmdRow = new QHBoxLayout;
    cmdRow->setSpacing(8);
    m_cmdEdit = new QLineEdit(ctrlBox);
    m_cmdEdit->setPlaceholderText(QStringLiteral("自定义命令，如 {\"cmd\":\"reset\"}"));
    m_cmdEdit->setMinimumHeight(54);
    m_btnSend = new QPushButton(QStringLiteral("发送"), ctrlBox);
    m_btnSend->setObjectName(QStringLiteral("sendBtn"));
    m_btnSend->setMinimumHeight(54);
    m_btnSend->setMinimumWidth(78);
    cmdRow->addWidget(m_cmdEdit, 1);
    cmdRow->addWidget(m_btnSend);
    ctrlLay->addLayout(cmdRow);

    v->addWidget(ctrlBox);

    // ---------- 日志 ----------
    auto *logBox = new QGroupBox(QStringLiteral("运行日志"), content);
    auto *logLay = new QVBoxLayout(logBox);
    logLay->setContentsMargins(12, 18, 12, 12);
    m_logView = new QTextEdit(logBox);
    m_logView->setReadOnly(true);
    m_logView->document()->setMaximumBlockCount(200);
    m_logView->setMinimumHeight(112);
    m_logView->setMaximumHeight(150);
    logLay->addWidget(m_logView);
    v->addWidget(logBox);

    v->addStretch(1);

    scroll->setWidget(content);
    setCentralWidget(scroll);
}

void MainWindow::applyTheme()
{
    setStyleSheet(QStringLiteral(R"(
        QMainWindow, QWidget#scrollContent { background:#12161C; }
        QScrollArea { background:#12161C; border:none; }
        QFrame#dataCard { background:#1A2028; border:1px solid #2B3541; border-radius:16px; }
        QGroupBox {
            background:#161B22; border:1px solid #2B3541; border-radius:14px;
            margin-top:16px; padding:16px 10px 10px 10px;
            color:#8FA3BF; font-size:9.5pt;
        }
        QGroupBox::title { subcontrol-origin:margin; left:14px; padding:0 6px; color:#8FA3BF; }
        QPushButton {
            background:#232A33; color:#D6DEE8; border:1px solid #2B3541;
            border-radius:10px; padding:6px 12px; font-size:10pt;
        }
        QPushButton:pressed { background:#2C3540; }
        QPushButton#ctrlBtn { font-size:11pt; border-radius:12px; }
        QPushButton#ctrlBtn:checked { background:#22C1C3; color:#08131A; border:none; font-weight:700; }
        QPushButton#sendBtn { background:#22C1C3; color:#08131A; border:none; font-weight:600; }
        QPushButton#powerBtn { font-size:11.5pt; border-radius:12px; font-weight:600;
                               background:#3A161A; color:#FF8095; border:1px solid #7A2A33; }
        QPushButton#powerBtn:checked { background:#12301F; color:#4ADE80; border:1px solid #1E5138; }
        QProgressBar { background:#1E242C; border:1px solid #2B3541; border-radius:5px; }
        QProgressBar::chunk { background:#22C1C3; border-radius:4px; }
        QCheckBox { color:#C9D4E0; font-size:9.5pt; spacing:8px; }
        QCheckBox::indicator { width:22px; height:22px; border-radius:6px; }
        QCheckBox::indicator:unchecked { background-color:#1E242C; border:1px solid #2B3541; }
        QCheckBox::indicator:checked { background-color:#22C1C3; border:1px solid #7FE7E8; }
        QLineEdit, QDoubleSpinBox {
            background:#1E242C; color:#E6EDF5; border:1px solid #2B3541;
            border-radius:8px; padding:5px 8px; font-size:10pt;
        }
        QLineEdit:focus, QDoubleSpinBox:focus { border:1px solid #22C1C3; }
        QTextEdit { background:#10151B; color:#93A1B1; border:1px solid #2B3541;
                    border-radius:10px; font-size:8.5pt; padding:6px; }
        QScrollBar:vertical { background:transparent; width:6px; margin:0; }
        QScrollBar::handle:vertical { background:#2B3541; border-radius:3px; min-height:30px; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
    )"));
}

// ================================================================ 配置持久化

void MainWindow::loadSettings()
{
    QSettings s;
    s.beginGroup(QStringLiteral("cloud"));
    const QString modeStr = s.value(QStringLiteral("mode"), QStringLiteral("thingmodel")).toString();
    m_cfg.mode        = (modeStr == QStringLiteral("datastream")) ? ApiMode::DataStream
                                                                  : ApiMode::ThingModel;
    m_cfg.baseUrl     = s.value(QStringLiteral("baseUrl"),     m_cfg.baseUrl).toString();
    m_cfg.productId   = s.value(QStringLiteral("productId"),   m_cfg.productId).toString();
    m_cfg.deviceName  = s.value(QStringLiteral("deviceName"),  m_cfg.deviceName).toString();
    m_cfg.accessKey   = s.value(QStringLiteral("accessKey"),   m_cfg.accessKey).toString();
    m_cfg.rawToken    = s.value(QStringLiteral("rawToken"),    m_cfg.rawToken).toString();
    m_cfg.deviceId    = s.value(QStringLiteral("deviceId"),    m_cfg.deviceId).toString();
    m_cfg.apiKey      = s.value(QStringLiteral("apiKey"),      m_cfg.apiKey).toString();
    m_cfg.tempId      = s.value(QStringLiteral("tempId"),      m_cfg.tempId).toString();
    m_cfg.humId       = s.value(QStringLiteral("humId"),       m_cfg.humId).toString();
    m_cfg.ledId       = s.value(QStringLiteral("ledId"),       m_cfg.ledId).toString();
    m_cfg.buzzerId    = s.value(QStringLiteral("buzzerId"),    m_cfg.buzzerId).toString();
    m_cfg.cmdId       = s.value(QStringLiteral("cmdId"),       m_cfg.cmdId).toString();
    m_cfg.pollSeconds = s.value(QStringLiteral("pollSeconds"), 5).toInt();
    s.endGroup();

    s.beginGroup(QStringLiteral("alarm"));
    m_chkAlarmEnabled->setChecked(s.value(QStringLiteral("enabled"), true).toBool());
    m_tempHigh->setValue(s.value(QStringLiteral("tempHigh"), 35.0).toDouble());
    m_tempLow->setValue (s.value(QStringLiteral("tempLow"),  5.0 ).toDouble());
    m_humHigh->setValue (s.value(QStringLiteral("humHigh"),  80.0).toDouble());
    m_humLow->setValue  (s.value(QStringLiteral("humLow"),   20.0).toDouble());
    m_chkAutoLink->setChecked(s.value(QStringLiteral("autoLink"), true).toBool());
    m_chkBlink->setChecked   (s.value(QStringLiteral("blinkLink"), false).toBool());
    s.endGroup();

    s.beginGroup(QStringLiteral("safe"));
    m_tiltLimit->setValue    (s.value(QStringLiteral("tiltLimit"),  30.0 ).toDouble());
    m_smokeWarn->setValue    (s.value(QStringLiteral("smokeWarn"),  300.0).toDouble());
    m_smokeFire->setValue    (s.value(QStringLiteral("smokeFire"),  800.0).toDouble());
    m_lossLimit->setValue    (s.value(QStringLiteral("lossLimit"),  100.0).toDouble());
    m_chkAutoPower->setChecked(s.value(QStringLiteral("autoPower"), true).toBool());
    s.endGroup();
    // 演示开关故意不持久化：每次启动都从真实数据开始
}

void MainWindow::saveSettings()
{
    QSettings s;
    s.beginGroup(QStringLiteral("cloud"));
    s.setValue(QStringLiteral("mode"), m_cfg.mode == ApiMode::DataStream
                                           ? QStringLiteral("datastream")
                                           : QStringLiteral("thingmodel"));
    s.setValue(QStringLiteral("baseUrl"),     m_cfg.baseUrl);
    s.setValue(QStringLiteral("productId"),   m_cfg.productId);
    s.setValue(QStringLiteral("deviceName"),  m_cfg.deviceName);
    s.setValue(QStringLiteral("accessKey"),   m_cfg.accessKey);
    s.setValue(QStringLiteral("rawToken"),    m_cfg.rawToken);
    s.setValue(QStringLiteral("deviceId"),    m_cfg.deviceId);
    s.setValue(QStringLiteral("apiKey"),      m_cfg.apiKey);
    s.setValue(QStringLiteral("tempId"),      m_cfg.tempId);
    s.setValue(QStringLiteral("humId"),       m_cfg.humId);
    s.setValue(QStringLiteral("ledId"),       m_cfg.ledId);
    s.setValue(QStringLiteral("buzzerId"),    m_cfg.buzzerId);
    s.setValue(QStringLiteral("cmdId"),       m_cfg.cmdId);
    s.setValue(QStringLiteral("pollSeconds"), m_cfg.pollSeconds);
    s.endGroup();

    s.beginGroup(QStringLiteral("alarm"));
    s.setValue(QStringLiteral("enabled"),   m_chkAlarmEnabled->isChecked());
    s.setValue(QStringLiteral("tempHigh"),  m_tempHigh->value());
    s.setValue(QStringLiteral("tempLow"),   m_tempLow->value());
    s.setValue(QStringLiteral("humHigh"),   m_humHigh->value());
    s.setValue(QStringLiteral("humLow"),    m_humLow->value());
    s.setValue(QStringLiteral("autoLink"),  m_chkAutoLink->isChecked());
    s.setValue(QStringLiteral("blinkLink"), m_chkBlink->isChecked());
    s.endGroup();

    s.beginGroup(QStringLiteral("safe"));
    s.setValue(QStringLiteral("tiltLimit"),  m_tiltLimit->value());
    s.setValue(QStringLiteral("smokeWarn"),  m_smokeWarn->value());
    s.setValue(QStringLiteral("smokeFire"),  m_smokeFire->value());
    s.setValue(QStringLiteral("lossLimit"),  m_lossLimit->value());
    s.setValue(QStringLiteral("autoPower"),  m_chkAutoPower->isChecked());
    s.endGroup();
}

// ================================================================ 槽函数

void MainWindow::onPoll()
{
    m_lastUpdate->setText(QStringLiteral("正在读取云端…"));
    m_client->fetchReadings();
}

void MainWindow::onReadings(const OneNetReading &rd)
{
    setOnline(true);
    m_lastError.clear();

    if (rd.hasTemperature)
        m_tempValue->setText(QString::number(rd.temperature, 'f', 1));
    if (rd.hasHumidity)
        m_humValue->setText(QString::number(rd.humidity, 'f', 1));

    // 同一条云端数据不重复进曲线，避免设备离线时画出一堆重复点
    const qint64 sampleMs = rd.time.isValid() ? rd.time.toMSecsSinceEpoch() : -1;
    if (sampleMs < 0 || sampleMs != m_lastSampleMs) {
        m_lastSampleMs = sampleMs;
        if (rd.hasTemperature && rd.hasHumidity)
            m_chart->appendSample(rd.temperature, rd.humidity);
        else if (rd.hasTemperature)
            m_chart->appendSample(rd.temperature, 0.0);
    }

    // 数据时间 + 滞后提示：设备离线时一眼能看出来数据是旧的
    if (rd.time.isValid()) {
        const QDateTime dataTime = rd.time;
        const qint64 age = dataTime.secsTo(QDateTime::currentDateTime());
        if (age > 90) {
            QString human;
            if (age < 3600)
                human = QStringLiteral("%1 分钟前").arg(age / 60);
            else if (age < 86400)
                human = QStringLiteral("%1 小时前").arg(age / 3600);
            else
                human = QStringLiteral("%1 天前").arg(age / 86400);
            m_lastUpdate->setText(QStringLiteral("数据时间 %1（%2）")
                                      .arg(dataTime.toString(QStringLiteral("MM-dd HH:mm")), human));
            m_lastUpdate->setStyleSheet(QStringLiteral("color:#E8A33D; font-size:9pt;"));
        } else {
            m_lastUpdate->setText(QStringLiteral("数据时间 %1")
                                      .arg(dataTime.toString(QStringLiteral("HH:mm:ss"))));
            m_lastUpdate->setStyleSheet(QStringLiteral("color:#6E7C8C; font-size:9pt;"));
        }
    } else {
        m_lastUpdate->setText(QStringLiteral("更新于 %1")
                                  .arg(rd.localTime.toString(QStringLiteral("HH:mm:ss"))));
        m_lastUpdate->setStyleSheet(QStringLiteral("color:#6E7C8C; font-size:9pt;"));
    }

    // 同步云端真实状态到按钮，避免界面和实际不一致
    if (rd.hasLed) {
        m_ledOn = rd.ledOn;
        const QSignalBlocker blocker(m_btnLed);
        m_btnLed->setChecked(m_ledOn);
    }
    if (rd.hasBuzzer) {
        m_buzzerOn = rd.buzzerOn;
        const QSignalBlocker blocker(m_btnBuzzer);
        m_btnBuzzer->setChecked(m_buzzerOn);
    }
    updateControlTexts();

    evaluateAlarm(rd.hasTemperature, rd.temperature, rd.hasHumidity, rd.humidity);

    // 姿态 / 烟雾 / 火焰 → 安全判定（演示模式期间由本地数据接管）
    if (!m_simOn) {
        GuardInput gi;
        gi.hasPitch = rd.hasPitch; gi.pitch = rd.pitch;
        gi.hasRoll  = rd.hasRoll;  gi.roll  = rd.roll;
        gi.hasSmoke = rd.hasSmoke; gi.smoke = rd.smoke;
        gi.hasFlame = rd.hasFlame; gi.flame = rd.flame;
        runGuard(gi);
    }
}

void MainWindow::onClientError(const QString &message)
{
    setOnline(false);
    if (message != m_lastError) {          // 同样的错误不刷屏
        log(QStringLiteral("错误：") + message);
        m_lastError = message;
    }
    m_lastUpdate->setText(QStringLiteral("读取失败"));
    m_lastUpdate->setStyleSheet(QStringLiteral("color:#FF8095; font-size:9pt;"));
}

void MainWindow::onSwitchSent(const QString &identifier, bool ok, const QString &message)
{
    log(QStringLiteral("控制 %1 %2：%3")
            .arg(identifier, ok ? QStringLiteral("成功") : QStringLiteral("失败"), message));
}

void MainWindow::onCommandSent(bool ok, const QString &message)
{
    log(QStringLiteral("命令 %1：%2")
            .arg(ok ? QStringLiteral("已发送") : QStringLiteral("失败"), message));
}

void MainWindow::onBusyChanged(bool busy)
{
    m_btnRefresh->setEnabled(!busy);
    m_btnRefresh->setText(busy ? QStringLiteral("读取…") : QStringLiteral("刷新"));
}

void MainWindow::onSettings()
{
    SettingsDialog dlg(m_cfg, this);
    if (dlg.exec() != QDialog::Accepted)
        return;

    m_cfg = dlg.config();
    m_client->setConfig(m_cfg);
    saveSettings();
    m_pollTimer->start(qMax(1, m_cfg.pollSeconds) * 1000);
    m_lastError.clear();

    log(QStringLiteral("配置已更新（%1）")
            .arg(m_cfg.mode == ApiMode::ThingModel ? QStringLiteral("新版物模型")
                                                   : QStringLiteral("旧版数据流")));
    m_deviceStatus = -1;               // 换了产品/设备，状态重新判定
    updateStatusChip();
    m_client->fetchDeviceStatus();
    onPoll();
}

void MainWindow::onToggleLed(bool wantOn)
{
    m_ledOn = wantOn;
    updateControlTexts();
    pushSwitch(m_cfg.ledId, wantOn);
    log(QStringLiteral("下发 LED = %1").arg(wantOn ? QStringLiteral("开") : QStringLiteral("关")));
}

void MainWindow::onToggleBuzzer(bool wantOn)
{
    m_buzzerOn = wantOn;
    updateControlTexts();
    pushSwitch(m_cfg.buzzerId, wantOn);
    log(QStringLiteral("下发 蜂鸣器 = %1").arg(wantOn ? QStringLiteral("开") : QStringLiteral("关")));
}

void MainWindow::onSendCommand()
{
    const QString text = m_cmdEdit->text().trimmed();
    if (text.isEmpty()) {
        log(QStringLiteral("命令内容为空，未发送"));
        return;
    }
    m_client->sendCommand(text);
    log(QStringLiteral("发送命令：") + text);
    m_cmdEdit->clear();
}

void MainWindow::onAlarmBlink()
{
    m_blinkOn = !m_blinkOn;

    if (m_blinkOn) {
        m_alarmBanner->setStyleSheet(QStringLiteral(
            "background:#4A1418; color:#FF8A99; border:1px solid #8A2A35;"
            "border-radius:12px; padding:8px; font-size:10pt; font-weight:700;"));
    } else {
        m_alarmBanner->setStyleSheet(QStringLiteral(
            "background:#241015; color:#C98A93; border:1px solid #4A2029;"
            "border-radius:12px; padding:8px; font-size:10pt;"));
    }
    m_chart->setAlarm(m_blinkOn);
}

void MainWindow::onLinkBlink()
{
    if (!m_alarmActive)
        return;
    m_linkState = !m_linkState;
    pushSwitch(m_cfg.ledId, m_linkState);
    pushSwitch(m_cfg.buzzerId, m_linkState);
}

// ================================================================ 内部

void MainWindow::log(const QString &text)
{
    m_logView->append(QStringLiteral("[%1] %2")
                          .arg(QTime::currentTime().toString(QStringLiteral("HH:mm:ss")), text));
}

void MainWindow::setOnline(bool on)
{
    // 注意：这里只代表「App 能不能调通云端接口」
    // 设备是否真的连在平台上，由 /device/detail 的 status 单独判断
    m_online = on;
    updateStatusChip();
}

/**
 * 状态标签统一决策
 *  未调通云端            → ● 未连接（红）
 *  云端通 + 设备在线       → ● 设备在线（绿）
 *  云端通 + 设备离线       → ● 设备离线（红）
 *  云端通 + 设备未激活     → ● 未激活（灰）
 *  云端通 + 状态未知       → ● 云端已连接（青）
 */
void MainWindow::updateStatusChip()
{
    QString text, qss;

    if (!m_online) {
        text = QStringLiteral("● 未连接");
        qss  = QStringLiteral("background:#3A161A; color:#FF8095; border-radius:12px;"
                              "padding:2px 10px; font-size:9pt;");
    } else {
        switch (m_deviceStatus) {
        case 1:
            text = QStringLiteral("● 设备在线");
            qss  = QStringLiteral("background:#12301F; color:#4ADE80; border-radius:12px;"
                                  "padding:2px 10px; font-size:9pt;");
            break;
        case 0:
            text = QStringLiteral("● 设备离线");
            qss  = QStringLiteral("background:#3A161A; color:#FF8095; border-radius:12px;"
                                  "padding:2px 10px; font-size:9pt;");
            break;
        case 2:
            text = QStringLiteral("● 未激活");
            qss  = QStringLiteral("background:#2A2F35; color:#B0B8C2; border-radius:12px;"
                                  "padding:2px 10px; font-size:9pt;");
            break;
        default:
            text = QStringLiteral("● 云端已连接");
            qss  = QStringLiteral("background:#16333A; color:#5ED6D8; border-radius:12px;"
                                  "padding:2px 10px; font-size:9pt;");
            break;
        }
    }

    m_statusChip->setText(text);
    m_statusChip->setStyleSheet(qss);
}

void MainWindow::onDeviceStatus(int status, const QString &lastConnection)
{
    const bool changed = (status != m_deviceStatus);
    m_deviceStatus = status;
    m_lastConnection = lastConnection;
    updateStatusChip();

    if (!changed)
        return;                        // 状态没变就不刷日志

    QString text;
    switch (status) {
    case 0:  text = QStringLiteral("设备离线");     break;
    case 1:  text = QStringLiteral("设备在线");     break;
    case 2:  text = QStringLiteral("设备未激活");   break;
    default: text = QStringLiteral("设备状态未知"); break;
    }

    QString extra;
    if (!lastConnection.isEmpty()) {
        QDateTime t = QDateTime::fromString(lastConnection, Qt::ISODateWithMs);
        if (!t.isValid())
            t = QDateTime::fromString(lastConnection, Qt::ISODate);
        if (t.isValid())
            extra = QStringLiteral("，最后连接 %1").arg(t.toString(QStringLiteral("MM-dd HH:mm")));
    }
    log(QStringLiteral("设备状态：%1%2").arg(text, extra));
}

void MainWindow::evaluateAlarm(bool hasTemp, double temp, bool hasHum, double hum)
{
    bool alarm = false;
    QStringList reasons;

    if (m_chkAlarmEnabled->isChecked()) {
        if (hasTemp) {
            if (temp > m_tempHigh->value()) {
                alarm = true;
                reasons << QStringLiteral("温度 %1℃ 高于上限 %2℃")
                               .arg(temp, 0, 'f', 1).arg(m_tempHigh->value(), 0, 'f', 1);
            } else if (temp < m_tempLow->value()) {
                alarm = true;
                reasons << QStringLiteral("温度 %1℃ 低于下限 %2℃")
                               .arg(temp, 0, 'f', 1).arg(m_tempLow->value(), 0, 'f', 1);
            }
        }
        if (hasHum) {
            if (hum > m_humHigh->value()) {
                alarm = true;
                reasons << QStringLiteral("湿度 %1%RH 高于上限 %2%RH")
                               .arg(hum, 0, 'f', 1).arg(m_humHigh->value(), 0, 'f', 1);
            } else if (hum < m_humLow->value()) {
                alarm = true;
                reasons << QStringLiteral("湿度 %1%RH 低于下限 %2%RH")
                               .arg(hum, 0, 'f', 1).arg(m_humLow->value(), 0, 'f', 1);
            }
        }
    }

    const bool changed = (alarm != m_alarmActive);
    m_alarmActive = alarm;

    if (alarm) {
        m_alarmBanner->setText(QStringLiteral("⚠ 预警　") + reasons.join(QStringLiteral("；")));
        m_alarmBanner->show();
        if (!m_blinkTimer->isActive())
            m_blinkTimer->start();
    } else {
        m_alarmBanner->hide();
        m_blinkTimer->stop();
        m_blinkOn = false;
        m_chart->setAlarm(false);
    }

    if (!changed)
        return;

    // 状态切换时才联动，避免每 5 秒都往云端写一次
    log(alarm ? QStringLiteral("进入预警：") + reasons.join(QStringLiteral("；"))
              : QStringLiteral("预警解除"));

    const bool autoLink = m_chkAutoLink->isChecked();
    if (autoLink) {
        pushSwitch(m_cfg.ledId, alarm);
        pushSwitch(m_cfg.buzzerId, alarm);

        m_ledOn    = alarm;
        m_buzzerOn = alarm;
        {
            const QSignalBlocker b1(m_btnLed);
            const QSignalBlocker b2(m_btnBuzzer);
            m_btnLed->setChecked(alarm);
            m_btnBuzzer->setChecked(alarm);
        }
        updateControlTexts();
    }

    if (alarm && autoLink && m_chkBlink->isChecked()) {
        m_linkState = true;
        m_linkTimer->start();
    } else {
        m_linkTimer->stop();
        m_linkState = false;
    }
}

/** 同一标识 1 秒内不重复下发（OneNET 对单设备下发有间隔限制） */
void MainWindow::pushSwitch(const QString &identifier, bool on)
{
    if (identifier.trimmed().isEmpty())
        return;

    const qint64 now = QDateTime::currentMSecsSinceEpoch();
    if (m_lastSwitchMs.contains(identifier) && now - m_lastSwitchMs.value(identifier) < 900)
        return;
    m_lastSwitchMs.insert(identifier, now);

    m_client->setSwitch(identifier, on);
}

void MainWindow::updateControlTexts()
{
    m_btnLed->setText(m_ledOn ? QStringLiteral("LED：开") : QStringLiteral("LED：关"));
    m_btnBuzzer->setText(m_buzzerOn ? QStringLiteral("蜂鸣器：开") : QStringLiteral("蜂鸣器：关"));
    m_btnPower->setText(m_powerOn ? QStringLiteral("设备电源：通电")
                                  : QStringLiteral("设备电源：已断电"));
}

// ================================================================ 姿态 / 火情 / 损失

/** 把界面上的四个阈值灌进判定引擎 */
void MainWindow::refreshGuardConfig()
{
    GuardConfig c;
    c.tiltLimit = m_tiltLimit->value();
    c.smokeWarn = m_smokeWarn->value();
    c.smokeFire = m_smokeFire->value();
    c.lossLimit = m_lossLimit->value();
    // 火警线不能低于预警线，否则等级判定会互相打架
    if (c.smokeFire < c.smokeWarn)
        c.smokeFire = c.smokeWarn;
    m_guard.setConfig(c);
}

void MainWindow::onSafetyThresholdChanged()
{
    refreshGuardConfig();      // 下一轮评估就按新阈值判，已累计的损失分不清零
}

/**
 * 安全判定统一入口
 *  - dt 由两次调用的时间差算出，用于损失累计
 *  - 火情一旦不是「安全」，立刻按需断电
 *  - 损失达到阈值后锁定「不值得挽救」，不再自动恢复
 */
void MainWindow::runGuard(const GuardInput &in)
{
    // 云端一个安全类属性都没有：保持「未启用」提示，不计时也不涨损失
    if (!in.hasPitch && !in.hasRoll && !in.hasSmoke && !in.hasFlame)
        return;

    const qint64 now = QDateTime::currentMSecsSinceEpoch();
    const double dt  = (m_lastGuardMs > 0) ? double(now - m_lastGuardMs) / 1000.0 : 0.0;
    m_lastGuardMs = now;

    const GuardDecision dec = m_guard.evaluate(in, dt);
    updateSafetyUi(dec);

    // 倾角分量原文（合成角在 dec 里，分量值只有输入里有）
    QStringList parts;
    if (in.hasPitch) parts << QStringLiteral("俯仰 %1°").arg(in.pitch, 0, 'f', 1);
    if (in.hasRoll)  parts << QStringLiteral("横滚 %1°").arg(in.roll, 0, 'f', 1);
    m_tiltSub->setText(parts.isEmpty() ? QStringLiteral("俯仰 -- · 横滚 --")
                                       : parts.join(QStringLiteral(" · ")));

    // ---- 等级变化才刷日志，避免每 5 秒刷屏 ----
    if (dec.level != m_lastLevel) {
        log(QStringLiteral("火情等级 %1 → %2").arg(levelName(m_lastLevel), levelName(dec.level)));
        m_lastLevel = dec.level;
    }

    // ---- 火情 → 立即断电（只触发一次，避免重复下发）----
    if (dec.shouldCutPower && m_chkAutoPower->isChecked() && !m_powerCut) {
        m_powerCut = true;
        m_powerOn  = false;
        {
            const QSignalBlocker b(m_btnPower);
            m_btnPower->setChecked(false);
        }
        updateControlTexts();
        if (m_simOn) {
            log(QStringLiteral("【演示】判定为「%1」→ 模拟断电（未联云端）")
                    .arg(levelName(dec.level)));
        } else {
            pushPower(false);
            log(QStringLiteral("判定为「%1」→ 已下发断电，防止火灾继续损坏设备")
                    .arg(levelName(dec.level)));
        }
    }

    // 火情解除：出于安全不自动上电，只提示
    if (!dec.shouldCutPower && m_powerCut) {
        m_powerCut = false;
        log(QStringLiteral("火情已解除，电源保持断开；确认现场安全后手动点「设备电源」恢复"));
    }

    // ---- 「不值得挽救」只提示一次 ----
    if (dec.lossExceeded && !m_lastLossLog) {
        m_lastLossLog = true;
        log(QStringLiteral("损失累计 %1 分 ≥ 阈值 %2 分 → 判定不值得挽救，保持断电")
                .arg(dec.lossScore, 0, 'f', 0)
                .arg(dec.lossLimit, 0, 'f', 0));
    }
}

/** 只负责把判定结果画到界面上 */
void MainWindow::updateSafetyUi(const GuardDecision &dec)
{
    // ---- 倾角 ----
    if (dec.hasTilt) {
        m_tiltValue->setText(QString::number(dec.tiltAngle, 'f', 1));
        if (dec.tiltUnsafe) {
            m_tiltValue->setStyleSheet(QStringLiteral("color:#FF8095; font-size:28pt; font-weight:700;"));
            m_tiltChip->setText(QStringLiteral("放置不安全"));
            m_tiltChip->setStyleSheet(QStringLiteral(
                "background:#3A161A; color:#FF8095; border-radius:10px;"
                "padding:2px 10px; font-size:9pt;"));
        } else {
            m_tiltValue->setStyleSheet(QStringLiteral("color:#A78BFA; font-size:28pt; font-weight:700;"));
            m_tiltChip->setText(QStringLiteral("放置安全"));
            m_tiltChip->setStyleSheet(QStringLiteral(
                "background:#12301F; color:#4ADE80; border-radius:10px;"
                "padding:2px 10px; font-size:9pt;"));
        }
    } else {
        m_tiltValue->setText(QStringLiteral("--"));
        m_tiltValue->setStyleSheet(QStringLiteral("color:#5E6A78; font-size:28pt; font-weight:700;"));
        m_tiltChip->setText(QStringLiteral("无姿态数据"));
        m_tiltChip->setStyleSheet(QStringLiteral(
            "background:#2A2F35; color:#B0B8C2; border-radius:10px;"
            "padding:2px 10px; font-size:9pt;"));
    }

    // ---- 烟雾 / 火焰 ----
    m_smokeValue->setText(dec.hasSmoke ? QString::number(dec.smoke, 'f', 0) : QStringLiteral("--"));
    if (dec.hasFlame)
        m_flameValue->setText(dec.flame != 0 ? QStringLiteral("有") : QStringLiteral("无"));
    else
        m_flameValue->setText(QStringLiteral("--"));

    // ---- 火情结论 ----
    QString qss;
    switch (dec.level) {
    case FireLevel::Gone:
        qss = QStringLiteral("background:#4A1418; color:#FF8A99; border:1px solid #8A2A35;"
                             "border-radius:12px; padding:8px; font-size:10pt; font-weight:700;");
        break;
    case FireLevel::Fire:
        qss = QStringLiteral("background:#3A161A; color:#FF7A8A; border:1px solid #7A2A33;"
                             "border-radius:12px; padding:8px; font-size:10pt; font-weight:700;");
        break;
    case FireLevel::Warn:
        qss = QStringLiteral("background:#3A2A12; color:#E8A33D; border:1px solid #6A4A1E;"
                             "border-radius:12px; padding:8px; font-size:10pt; font-weight:600;");
        break;
    default:
        if (dec.tiltUnsafe)
            qss = QStringLiteral("background:#3A2A12; color:#E8A33D; border:1px solid #6A4A1E;"
                                 "border-radius:12px; padding:8px; font-size:10pt; font-weight:600;");
        else
            qss = QStringLiteral("background:#12291F; color:#5FD69B; border:1px solid #1E5138;"
                                 "border-radius:12px; padding:8px; font-size:10pt; font-weight:600;");
        break;
    }
    QString banner = dec.headline;
    if (!dec.detail.isEmpty())
        banner += QStringLiteral("\n") + dec.detail;
    m_fireBanner->setText(banner);
    m_fireBanner->setStyleSheet(qss);

    // ---- 损失进度 ----
    const double lim = qMax(1.0, dec.lossLimit);
    const int pct = qBound(0, int(qRound(dec.lossScore / lim * 100.0)), 100);
    m_lossBar->setValue(pct);

    QString chunk = QStringLiteral("#22C1C3");
    if (dec.level == FireLevel::Fire || dec.level == FireLevel::Gone)
        chunk = QStringLiteral("#FF5C6C");
    else if (dec.level == FireLevel::Warn)
        chunk = QStringLiteral("#E8A33D");
    m_lossBar->setStyleSheet(QStringLiteral(
        "QProgressBar { background:#1E242C; border:1px solid #2B3541; border-radius:5px; }"
        "QProgressBar::chunk { background:%1; border-radius:4px; }").arg(chunk));

    m_lossText->setText(QStringLiteral("%1 / %2 分%3")
                            .arg(dec.lossScore, 0, 'f', 0)
                            .arg(dec.lossLimit, 0, 'f', 0)
                            .arg(dec.lossExceeded ? QStringLiteral("（已超阈值）") : QString()));
}

/** 演示时间轴：约 8s 正常 → 10s 倾斜 → 14s 烟雾预警 → 27s 火警 → 累计到 100 分判放弃 */
void MainWindow::onSimTick()
{
    ++m_simTick;
    GuardInput gi;
    if (m_simTick <= 8) {                    // 正常：倾角小、烟雾低
        gi.hasPitch = true; gi.pitch = 4.0;
        gi.hasRoll  = true; gi.roll  = 6.0;
        gi.hasSmoke = true; gi.smoke = 110.0;
        gi.hasFlame = true; gi.flame = 0;
    } else if (m_simTick <= 18) {             // 倾斜 40°：只提示放置不安全
        gi.hasPitch = true; gi.pitch = 40.0;
        gi.hasRoll  = true; gi.roll  = 2.0;
        gi.hasSmoke = true; gi.smoke = 110.0;
        gi.hasFlame = true; gi.flame = 0;
    } else if (m_simTick <= 32) {             // 烟雾超预警线：触发断电
        gi.hasPitch = true; gi.pitch = 3.0;
        gi.hasRoll  = true; gi.roll  = 5.0;
        gi.hasSmoke = true; gi.smoke = 380.0;
        gi.hasFlame = true; gi.flame = 0;
    } else if (m_simTick <= 60) {             // 明火 + 浓烟：火警
        gi.hasPitch = true; gi.pitch = 3.0;
        gi.hasRoll  = true; gi.roll  = 5.0;
        gi.hasSmoke = true; gi.smoke = 900.0;
        gi.hasFlame = true; gi.flame = 1;
    } else {                                  // 持续火警，损失继续累加直到超阈值
        gi.hasPitch = true; gi.pitch = 8.0;
        gi.hasRoll  = true; gi.roll  = 9.0;
        gi.hasSmoke = true; gi.smoke = 950.0;
        gi.hasFlame = true; gi.flame = 1;
    }
    runGuard(gi);
}

/** 手动通/断电：演示模式下只改界面，不碰云端 */
void MainWindow::onPowerToggle(bool wantOn)
{
    m_powerOn = wantOn;
    updateControlTexts();
    if (wantOn)
        m_powerCut = false;                 // 用户明确上电，解除「已断电」标记

    if (m_simOn) {
        log(QStringLiteral("【演示】设备电源 → %1（未联云端）")
                .arg(wantOn ? QStringLiteral("通电") : QStringLiteral("断电")));
        return;
    }
    pushPower(wantOn);
}

/** 电源属性下发：不节流，断电要即时生效 */
void MainWindow::pushPower(bool on)
{
    if (m_cfg.powerId.trimmed().isEmpty()) {
        log(QStringLiteral("未配置电源属性标识，断电指令未下发"));
        return;
    }
    m_client->setSwitch(m_cfg.powerId, on);
    log(QStringLiteral("下发 电源（%1）= %2")
            .arg(m_cfg.powerId, on ? QStringLiteral("true 通电") : QStringLiteral("false 断电")));
}
