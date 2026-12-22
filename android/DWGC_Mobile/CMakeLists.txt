cmake_minimum_required(VERSION 3.21)

project(DWGC_Mobile VERSION 0.1.10 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(Qt6 6.5 REQUIRED COMPONENTS Quick QuickControls2 Network)

qt_standard_project_setup(REQUIRES 6.5)

qt_add_executable(appDWGC_Mobile
    main.cpp
    udpclient.cpp
    udpclient.h
)

qt_add_qml_module(appDWGC_Mobile
    URI DWGC_Mobile
    VERSION 1.0
    QML_FILES
        Main.qml
)

set_target_properties(appDWGC_Mobile PROPERTIES
    QT_ANDROID_PACKAGE_NAME "com.dwgc.mobile"
    QT_ANDROID_APP_NAME "DWGC 摇杆"
    QT_ANDROID_VERSION_NAME "0.1.10"
    QT_ANDROID_VERSION_CODE 11
    QT_ANDROID_MIN_SDK_VERSION 26
    QT_ANDROID_TARGET_SDK_VERSION 36
    QT_ANDROID_PACKAGE_SOURCE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/android"
    WIN32_EXECUTABLE FALSE
    MACOSX_BUNDLE FALSE
)

target_link_libraries(appDWGC_Mobile PRIVATE Qt6::Quick Qt6::QuickControls2 Qt6::Network)

include(GNUInstallDirs)
install(TARGETS appDWGC_Mobile
    BUNDLE DESTINATION .
    RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}
    LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR}
)