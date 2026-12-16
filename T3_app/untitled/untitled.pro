# ============================================================
#  OneNET 环境监控 App —— 工程配置
#  构建系统必须是 qmake（本机没装 CMake/Ninja）
# ============================================================

QT += core gui widgets network

CONFIG += c++17

TARGET   = untitled
TEMPLATE = app

# 界面全部用代码布局（手机端不需要 .ui，也不需要 QMainWindow 菜单栏）
SOURCES += \
    main.cpp \
    mainwindow.cpp \
    onenetclient.cpp \
    settingsdialog.cpp \
    trendchart.cpp \
    fireguard.cpp

HEADERS += \
    mainwindow.h \
    onenetclient.h \
    settingsdialog.h \
    trendchart.h \
    fireguard.h

# 旧的 mainwindow.ui 已不再引用，文件本身保留不删

# ---------------- Android 打包段 ----------------
android {
    # ABI 由 Kit 决定：模拟器 -> x86_64 Kit，真机 -> arm64-v8a Kit
    # 千万不要写死 ANDROID_ABIS，否则单架构 Kit 会报找不到 .so
    ANDROID_MIN_SDK_VERSION    = 23
    ANDROID_TARGET_SDK_VERSION = 36
    ANDROID_VERSION_NAME       = 1.0
    ANDROID_VERSION_CODE       = 1
    # 明文 HTTP 调试用（默认走 https，见设置页）
    ANDROID_EXTRA_LIBS =
}

# 如果本机装了 android_openssl，就把它带进包（HTTPS 必需）
# 注意：KDAB 包的入口文件叫 openssl.pri（不是 ssl.pri），Qt 6.5+ 用 ssl_3 目录下的 libssl_3/libcrypto_3
ANDROID_OPENSSL_PRI = D:/QT/android_openssl/openssl.pri
exists($$ANDROID_OPENSSL_PRI) {
    android: include($$ANDROID_OPENSSL_PRI)
}

# Default rules for deployment.
qnx: target.path = /tmp/$${TARGET}/bin
else: unix:!android: target.path = /opt/$${TARGET}/bin
!isEmpty(target.path): INSTALLS += target
