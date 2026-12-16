QT = core
CONFIG += console c++17
CONFIG -= app_bundle
TARGET = fireguard_test
TEMPLATE = app
CONFIG += debug

INCLUDEPATH += ../untitled
SOURCES += main.cpp ../untitled/fireguard.cpp
HEADERS += ../untitled/fireguard.h
