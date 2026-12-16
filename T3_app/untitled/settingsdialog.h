#ifndef SETTINGSDIALOG_H
#define SETTINGSDIALOG_H

#include <QDialog>
#include "onenetclient.h"

class QComboBox;
class QLineEdit;
class QSpinBox;

/**
 * 云端参数设置页
 *  - 新版物模型：产品ID + 设备名 + access_key（自动签名）
 *  - 旧版数据流：设备ID + api-key
 *  - 功能点标识全部可改，适配不同物模型命名
 */
class SettingsDialog : public QDialog
{
    Q_OBJECT
public:
    explicit SettingsDialog(const OneNetConfig &cfg, QWidget *parent = nullptr);

    OneNetConfig config() const { return m_cfg; }

private:
    void buildUi();
    void onModeChanged(int index);
    void collect();

    OneNetConfig m_cfg;

    QComboBox *m_mode      = nullptr;
    QLineEdit *m_baseUrl   = nullptr;
    QLineEdit *m_pid       = nullptr;
    QLineEdit *m_device    = nullptr;
    QLineEdit *m_accessKey = nullptr;
    QLineEdit *m_rawToken  = nullptr;
    QLineEdit *m_deviceId  = nullptr;
    QLineEdit *m_apiKey    = nullptr;
    QLineEdit *m_tempId    = nullptr;
    QLineEdit *m_humId     = nullptr;
    QLineEdit *m_ledId     = nullptr;
    QLineEdit *m_buzzerId  = nullptr;
    QLineEdit *m_cmdId     = nullptr;
    QLineEdit *m_pitchId   = nullptr;
    QLineEdit *m_rollId    = nullptr;
    QLineEdit *m_smokeId   = nullptr;
    QLineEdit *m_flameId   = nullptr;
    QLineEdit *m_powerId   = nullptr;
    QSpinBox  *m_poll      = nullptr;
};

#endif // SETTINGSDIALOG_H
