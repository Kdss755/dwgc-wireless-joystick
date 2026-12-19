#include <QCoreApplication>
#include <QTimer>
#include <QDebug>
#include <QFile>
#include "udpclient.h"

static int failCount = 0;
static void say(const QString &s) { printf("%s\n", s.toUtf8().constData()); fflush(stdout); }

static void step(const QString &s) { printf("[TEST] %s\n", s.toUtf8().constData()); fflush(stdout); }
static void ok(const QString &s) { printf("[PASS] %s\n", s.toUtf8().constData()); fflush(stdout); }
static void fail(const QString &s) { ++failCount; printf("[FAIL] %s\n", s.toUtf8().constData()); fflush(stdout); }

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    qputenv("DWGC_FW_DIR", "D:\\DWGC\\_ota");
    UdpClient link;
    bool sawBackup = false, sawRestore = false, sawCal = false, sawOta = false, sawRaw = false;

    QObject::connect(&link, &UdpClient::logChanged, [&]() {
        const QString t = link.logText();
        static int lastLines = 0;
        const QStringList lines = t.split('\n');
        for (int i = lastLines; i < lines.size(); ++i)
            say(QStringLiteral("  app-log: ") + lines.at(i));
        lastLines = lines.size();
    });

    QObject::connect(&link, &UdpClient::rawChanged, [&]() {
        if (!sawRaw && link.rawLx() == 1650 && link.rawLy() == 1660 && link.rawRx() == 1670
            && link.rawRy() == 1640 && link.rawTrig() == 1700 && link.rawTrig() == 1700) {
            // 只要求五路中至少已经全部更新为非零；逐项在 1 s 内
        }
        if (link.rawLx() == 1650 && link.rawLy() == 1660 && link.rawRx() == 1670
            && link.rawRy() == 1640 && link.rawTrig() == 1700) {
            if (!sawRaw) {
                sawRaw = true;
                ok("校准引导 raw mV 五路读取：LX=1650 LY=1660 RX=1670 RY=1640 T=1700");
            }
        }
    });

    QObject::connect(&link, &UdpClient::calibrationFinished, [&](int cmd, int result) {
        say(QStringLiteral("[TEST] calibrationFinished cmd=%1 result=%2").arg(cmd).arg(result));
        if (cmd == 2 && result == 0) {
            if (!sawCal) {
                sawCal = true;
                ok("校准引导一键校准 UDP 触发并收到成功应答");
            }
            QTimer::singleShot(200, [&]() {
                link.setRawPolling(false);
                link.refreshFirmwareFiles();
                step("固件升级：列表=" + link.firmwareFiles().join(", "));
                if (link.firmwareFiles().isEmpty()) { fail("固件列表为空"); app.quit(); return; }
                link.startFirmwareUpgrade(QStringLiteral("DWGC_v0937.bin"));
            });
        } else if (cmd == 2 && result != 0) {
            fail(QString("校准命令被拒 result=%1").arg(result));
            app.quit();
        }
    });

    QObject::connect(&link, &UdpClient::configChanged, [&]() {
        const QString s = link.configStatus();
        say(QStringLiteral("[TEST] configStatus: ") + s);
        if (!sawBackup && s.startsWith(QStringLiteral("备份完成"))) {
            sawBackup = true;
            ok("本地 JSON 备份完成：" + s);
            if (!s.contains(QStringLiteral("3/4")))
                fail("备份计数不是 3/4（p4 应为空槽）");
            step("开始从本地 JSON 恢复…");
            link.restoreConfig();
        } else if (sawBackup && !sawRestore && s.startsWith(QStringLiteral("恢复完成"))) {
            sawRestore = true;
            ok("本地 JSON 恢复完成并切回档案：" + s);
            QTimer::singleShot(300, [&]() {
                if (link.profile() != 2) fail(QString("恢复后档案号不是 2，而是 %1").arg(link.profile()));
                else ok("恢复后自动切回档案 2");
                step("开始校准引导测试（raw 轮询 + 重置 + 一键校准）");
                link.setRawPolling(true);
                QTimer::singleShot(700, [&]() { link.resetExtremes(); });
                QTimer::singleShot(1100, [&]() { link.applyCalibration(); });
            });
        } else if (s.contains(QStringLiteral("失败")) || s.contains(QStringLiteral("超时"))) {
            fail("配置流程失败：" + s);
            app.quit();
        }
    });

    QObject::connect(&link, &UdpClient::otaChanged, [&]() {
        if (!link.otaBusy() && sawBackup && sawRestore && sawCal && !sawOta
            && link.otaStatus().startsWith(QStringLiteral("升级成功"))) {
            sawOta = true;
            ok("本地 AP HTTP OTA 上传成功：" + link.otaStatus());
            say(QStringLiteral("[TEST] otaProgress=%1").arg(link.otaProgress()));
            QTimer::singleShot(300, [&]() {
                bool all = sawBackup && sawRestore && sawCal && sawRaw && sawOta;
                if (all && failCount == 0) say(QStringLiteral("[RESULT] ALL PASS"));
                else say(QStringLiteral("[RESULT] FAIL count=%1").arg(failCount));
                app.exit(all && failCount == 0 ? 0 : 2);
            });
        } else if (link.otaStatus().contains(QStringLiteral("失败"))) {
            fail("OTA 失败：" + link.otaStatus());
            app.exit(2);
        }
    });

    QTimer::singleShot(800, [&]() {
        step("连接 127.0.0.1:4210…");
        link.start(QStringLiteral("127.0.0.1"));
    });
    QTimer::singleShot(1500, [&]() {
        if (!link.connected()) { fail("未连接模拟设备"); app.exit(2); return; }
        ok("UDP 握手/参数通道已连接");
        step("开始本地 JSON 备份…");
        link.backupConfig();
    });

    QTimer::singleShot(20000, [&]() {
        fail("测试总超时");
        say(QStringLiteral("[RESULT] FAIL timeout"));
        app.exit(2);
    });
    return app.exec();
}

