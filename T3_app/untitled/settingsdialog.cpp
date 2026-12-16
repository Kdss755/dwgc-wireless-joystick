#include "settingsdialog.h"

#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QFormLayout>
#include <QScrollArea>
#include <QComboBox>
#include <QLineEdit>
#include <QSpinBox>
#include <QLabel>
#include <QPushButton>
#include <QFrame>

namespace {

QLabel *sectionLabel(const QString &text)
{
    auto *l = new QLabel(text);
    l->setStyleSheet(QStringLiteral("color:#8FA3BF; font-weight:600; padding-top:12px;"));
    return l;
}

QLabel *hintLabel(const QString &text)
{
    auto *l = new QLabel(text);
    l->setWordWrap(true);
    l->setStyleSheet(QStringLiteral("color:#78889C; font-size:9pt;"));
    return l;
}

} // namespace

SettingsDialog::SettingsDialog(const OneNetConfig &cfg, QWidget *parent)
    : QDialog(parent)
    , m_cfg(cfg)
{
    buildUi();
}

void SettingsDialog::buildUi()
{
    setWindowTitle(QStringLiteral("云端设置"));
    resize(440, 680);

    setStyleSheet(QStringLiteral(R"(
        QDialog { background:#12161C; }
        QLabel  { color:#D6DEE8; }
        QLineEdit, QComboBox, QSpinBox {
            background:#1E242C; color:#E6EDF5; border:1px solid #2C3540;
            border-radius:8px; padding:6px 10px; font-size:10pt;
        }
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border:1px solid #22C1C3; }
        QLineEdit:disabled, QComboBox:disabled { color:#5E6A78; }
        QPushButton {
            background:#232A33; color:#D6DEE8; border:1px solid #2C3540;
            border-radius:10px; padding:8px 18px; font-size:10.5pt;
        }
        QPushButton#primaryBtn { background:#22C1C3; color:#08131A; border:none; font-weight:600; }
    )"));

    auto *root = new QVBoxLayout(this);
    root->setContentsMargins(0, 0, 0, 0);
    root->setSpacing(0);

    auto *scroll = new QScrollArea(this);
    scroll->setWidgetResizable(true);
    scroll->setFrameShape(QFrame::NoFrame);
    scroll->setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
    scroll->setStyleSheet(QStringLiteral(
        "QScrollArea{background:#12161C;border:none;}"
        "QScrollArea > QWidget > QWidget{background:#12161C;}"));

    auto *content = new QWidget;
    auto *form = new QFormLayout(content);
    form->setContentsMargins(16, 12, 16, 12);
    form->setSpacing(9);
    form->setRowWrapPolicy(QFormLayout::WrapAllRows);   // 手机上标签在输入框上方更好点

    const auto makeEdit = [content](const QString &text, const QString &placeholder) {
        auto *e = new QLineEdit(text, content);
        e->setPlaceholderText(placeholder);
        e->setMinimumHeight(46);
        e->setClearButtonEnabled(true);
        return e;
    };

    // ---------------- 接口模式 ----------------
    form->addRow(sectionLabel(QStringLiteral("接口模式")));

    m_mode = new QComboBox(content);
    m_mode->addItem(QStringLiteral("新版物模型（OneJSON）"));
    m_mode->addItem(QStringLiteral("旧版数据流（datastream）"));
    m_mode->setCurrentIndex(m_cfg.mode == ApiMode::ThingModel ? 0 : 1);
    m_mode->setMinimumHeight(46);
    form->addRow(QStringLiteral("数据接口"), m_mode);

    m_baseUrl = makeEdit(m_cfg.baseUrl, QStringLiteral("https://iot-api.heclouds.com"));
    form->addRow(QStringLiteral("接口地址"), m_baseUrl);

    m_pid = makeEdit(m_cfg.productId, QStringLiteral("如 Emmy79L1pK"));
    form->addRow(QStringLiteral("产品ID"), m_pid);

    m_device = makeEdit(m_cfg.deviceName, QStringLiteral("如 device"));
    form->addRow(QStringLiteral("设备名"), m_device);

    // ---------------- 鉴权 ----------------
    form->addRow(sectionLabel(QStringLiteral("鉴权")));

    m_accessKey = makeEdit(m_cfg.accessKey, QStringLiteral("API 访问密钥（base64），可留空"));
    m_accessKey->setEchoMode(QLineEdit::Normal);
    form->addRow(QStringLiteral("access_key"), m_accessKey);

    m_rawToken = makeEdit(m_cfg.rawToken, QStringLiteral("或把现成的 Authorization 整串粘这里"));
    form->addRow(QStringLiteral("直接粘贴 Token"), m_rawToken);

    form->addRow(hintLabel(QStringLiteral(
        "获取 access_key：OneNET 控制台 → 应用开发 / API访问 → 新建，"
        "复制出来的那串 base64 直接粘进来，App 会按官方算法自动算签名（有效期 1 小时）。\n"
        "填了「直接粘贴 Token」就优先用它，适合临时调试，注意 et 过期时间。")))
        ;

    // ---------------- 旧版专用 ----------------
    form->addRow(sectionLabel(QStringLiteral("旧版数据流专用")));

    m_deviceId = makeEdit(m_cfg.deviceId, QStringLiteral("旧版接口的设备ID（纯数字）"));
    form->addRow(QStringLiteral("设备ID"), m_deviceId);

    m_apiKey = makeEdit(m_cfg.apiKey, QStringLiteral("旧版 api-key"));
    form->addRow(QStringLiteral("api-key"), m_apiKey);

    // ---------------- 功能点 ----------------
    form->addRow(sectionLabel(QStringLiteral("物模型功能点标识")));

    m_tempId   = makeEdit(m_cfg.tempId,   QStringLiteral("tmp"));
    m_humId    = makeEdit(m_cfg.humId,    QStringLiteral("Humi"));
    m_ledId    = makeEdit(m_cfg.ledId,    QStringLiteral("LED"));
    m_buzzerId = makeEdit(m_cfg.buzzerId, QStringLiteral("Buzzer"));
    m_cmdId    = makeEdit(m_cfg.cmdId,    QStringLiteral("cmd"));
    m_pitchId  = makeEdit(m_cfg.pitchId,  QStringLiteral("pitch（俯仰角）"));
    m_rollId   = makeEdit(m_cfg.rollId,   QStringLiteral("roll（横滚角）"));
    m_smokeId  = makeEdit(m_cfg.smokeId,  QStringLiteral("smoke（烟雾 ppm）"));
    m_flameId  = makeEdit(m_cfg.flameId,  QStringLiteral("flame（火焰 0/1）"));
    m_powerId  = makeEdit(m_cfg.powerId,  QStringLiteral("power（bool，写 false 断电）"));

    form->addRow(QStringLiteral("温度"), m_tempId);
    form->addRow(QStringLiteral("湿度"), m_humId);
    form->addRow(QStringLiteral("LED"), m_ledId);
    form->addRow(QStringLiteral("蜂鸣器"), m_buzzerId);
    form->addRow(QStringLiteral("命令属性（string）"), m_cmdId);
    form->addRow(QStringLiteral("俯仰角"), m_pitchId);
    form->addRow(QStringLiteral("横滚角"), m_rollId);
    form->addRow(QStringLiteral("烟雾浓度"), m_smokeId);
    form->addRow(QStringLiteral("火焰检测"), m_flameId);
    form->addRow(QStringLiteral("电源/继电器"), m_powerId);

    form->addRow(hintLabel(QStringLiteral(
        "标识要和云端物模型里建的「属性标识符」完全一致。"
        "控制类属性请建成 bool（可读写），命令属性建成 string（可写）。\n"
        "姿态类属性不要建成 step=0.5 的 double，否则真实角度会被云端按步长拒收"
        "（物模型里 step 设 0.1 即可；烟雾同理）。")));

    // ---------------- 轮询 ----------------
    form->addRow(sectionLabel(QStringLiteral("数据刷新")));

    m_poll = new QSpinBox(content);
    m_poll->setRange(1, 120);
    m_poll->setSuffix(QStringLiteral(" 秒"));
    m_poll->setValue(m_cfg.pollSeconds);
    m_poll->setMinimumHeight(46);
    form->addRow(QStringLiteral("轮询间隔"), m_poll);

    scroll->setWidget(content);
    root->addWidget(scroll, 1);

    // ---------------- 底部按钮 ----------------
    auto *bar = new QWidget(this);
    auto *barLay = new QHBoxLayout(bar);
    barLay->setContentsMargins(16, 10, 16, 14);
    barLay->setSpacing(12);

    auto *btnCancel = new QPushButton(QStringLiteral("取消"), bar);
    auto *btnSave   = new QPushButton(QStringLiteral("保存"), bar);
    btnSave->setObjectName(QStringLiteral("primaryBtn"));
    btnCancel->setMinimumHeight(54);
    btnSave->setMinimumHeight(54);
    barLay->addWidget(btnCancel);
    barLay->addWidget(btnSave, 1);

    root->addWidget(bar);
    bar->setStyleSheet(QStringLiteral("background:#12161C;"));

    connect(btnCancel, &QPushButton::clicked, this, &SettingsDialog::reject);
    connect(btnSave,   &QPushButton::clicked, this, [this]() {
        collect();
        accept();
    });
    connect(m_mode, &QComboBox::currentIndexChanged,
            this, &SettingsDialog::onModeChanged);

    onModeChanged(m_mode->currentIndex());
}

/** 切模式时顺手把接口地址换成对应的默认域名，并禁用无关字段 */
void SettingsDialog::onModeChanged(int index)
{
    const bool dataStream = (index == 1);
    const QString base = m_baseUrl->text().trimmed();

    if (dataStream) {
        if (base.isEmpty() || base.contains(QStringLiteral("iot-api")))
            m_baseUrl->setText(QStringLiteral("http://api.heclouds.com"));
    } else {
        if (base.isEmpty() || base.startsWith(QStringLiteral("http://api.heclouds.com")))
            m_baseUrl->setText(QStringLiteral("https://iot-api.heclouds.com"));
    }

    m_deviceId->setEnabled(dataStream);
    m_apiKey->setEnabled(dataStream);
    m_accessKey->setEnabled(!dataStream);
    m_rawToken->setEnabled(!dataStream);
    m_cmdId->setEnabled(!dataStream);
}

void SettingsDialog::collect()
{
    m_cfg.mode        = (m_mode->currentIndex() == 1) ? ApiMode::DataStream : ApiMode::ThingModel;
    m_cfg.baseUrl     = m_baseUrl->text().trimmed();
    m_cfg.productId   = m_pid->text().trimmed();
    m_cfg.deviceName  = m_device->text().trimmed();
    m_cfg.accessKey   = m_accessKey->text().trimmed();
    m_cfg.rawToken    = m_rawToken->text().trimmed();
    m_cfg.deviceId    = m_deviceId->text().trimmed();
    m_cfg.apiKey      = m_apiKey->text().trimmed();
    m_cfg.tempId      = m_tempId->text().trimmed();
    m_cfg.humId       = m_humId->text().trimmed();
    m_cfg.ledId       = m_ledId->text().trimmed();
    m_cfg.buzzerId    = m_buzzerId->text().trimmed();
    m_cfg.cmdId       = m_cmdId->text().trimmed();
    m_cfg.pitchId     = m_pitchId->text().trimmed();
    m_cfg.rollId      = m_rollId->text().trimmed();
    m_cfg.smokeId     = m_smokeId->text().trimmed();
    m_cfg.flameId     = m_flameId->text().trimmed();
    m_cfg.powerId     = m_powerId->text().trimmed();
    m_cfg.pollSeconds = m_poll->value();

    // 兜底：标识被清空就回默认，避免请求打到空标识
    if (m_cfg.tempId.isEmpty())   m_cfg.tempId   = QStringLiteral("tmp");
    if (m_cfg.humId.isEmpty())    m_cfg.humId    = QStringLiteral("Humi");
    if (m_cfg.ledId.isEmpty())    m_cfg.ledId    = QStringLiteral("LED");
    if (m_cfg.buzzerId.isEmpty()) m_cfg.buzzerId = QStringLiteral("Buzzer");
    if (m_cfg.cmdId.isEmpty())    m_cfg.cmdId    = QStringLiteral("cmd");
    if (m_cfg.pitchId.isEmpty())  m_cfg.pitchId  = QStringLiteral("pitch");
    if (m_cfg.rollId.isEmpty())   m_cfg.rollId   = QStringLiteral("roll");
    if (m_cfg.smokeId.isEmpty())  m_cfg.smokeId  = QStringLiteral("smoke");
    if (m_cfg.flameId.isEmpty())  m_cfg.flameId  = QStringLiteral("flame");
    if (m_cfg.powerId.isEmpty())  m_cfg.powerId  = QStringLiteral("power");
}
