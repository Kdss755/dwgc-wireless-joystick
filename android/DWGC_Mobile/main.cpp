#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickStyle>

#include "udpclient.h"

#ifdef Q_OS_ANDROID
#include <QJniObject>
#include <QtCore/qcoreapplication_platform.h>

// 测 RTT/盯轴值时要长时间亮屏：熄屏后 Android 会冻结应用计时器与网络调度，
// 实测会把 RTT 抬到秒级，也会让交互显得发滞。给窗口加 FLAG_KEEP_SCREEN_ON(0x80)。
static void keepScreenOn()
{
    QJniObject activity = QNativeInterface::QAndroidApplication::context();
    if (!activity.isValid())
        return;
    QJniObject window = activity.callObjectMethod("getWindow", "()Landroid/view/Window;");
    if (window.isValid())
        window.callMethod<void>("addFlags", "(I)V", 0x80);
}
#endif

int main(int argc, char *argv[])
{
    QGuiApplication app(argc, argv);

#ifdef Q_OS_ANDROID
    keepScreenOn();
#endif
    QGuiApplication::setApplicationName(QStringLiteral("DWGC 摇杆"));
    QGuiApplication::setOrganizationName(QStringLiteral("DWGC"));
    // 与 CMakeLists.txt 的 QT_ANDROID_VERSION_NAME 保持一致：OTA 的 HTTP UA 从这里取版本，不再各处写死
    QGuiApplication::setApplicationVersion(QStringLiteral("0.1.10"));

    QQuickStyle::setStyle(QStringLiteral("Basic"));

    UdpClient link;
    QQmlApplicationEngine engine;
    engine.rootContext()->setContextProperty(QStringLiteral("link"), &link);

    QObject::connect(
        &engine, &QQmlApplicationEngine::objectCreationFailed,
        &app, []() { QCoreApplication::exit(-1); },
        Qt::QueuedConnection);
    engine.loadFromModule("DWGC_Mobile", "Main");

    return app.exec();
}