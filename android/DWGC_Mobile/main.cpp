#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickStyle>

#include "udpclient.h"

int main(int argc, char *argv[])
{
    QGuiApplication app(argc, argv);
    QGuiApplication::setApplicationName(QStringLiteral("DWGC 摇杆"));
    QGuiApplication::setOrganizationName(QStringLiteral("DWGC"));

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