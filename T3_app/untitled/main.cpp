#include "mainwindow.h"

#include <QApplication>
#include <QFont>

int main(int argc, char *argv[])
{
    QApplication a(argc, argv);

    QApplication::setApplicationName(QStringLiteral("OneNET环境监控"));
    QApplication::setOrganizationName(QStringLiteral("T3App"));

#if defined(Q_OS_ANDROID)
    // Android 上 Fusion 风格最稳，控件尺寸也一致
    QApplication::setStyle(QStringLiteral("Fusion"));
#endif

    // 字号统一用 pointSize，系统会按 DPI 缩放
    QFont f = a.font();
    f.setPointSizeF(10.0);
    a.setFont(f);

    MainWindow w;
    w.show();
    return QApplication::exec();
}
