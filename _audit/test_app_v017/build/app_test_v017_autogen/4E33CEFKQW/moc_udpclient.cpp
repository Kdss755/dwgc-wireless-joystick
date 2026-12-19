/****************************************************************************
** Meta object code from reading C++ file 'udpclient.h'
**
** Created by: The Qt Meta Object Compiler version 69 (Qt 6.10.3)
**
** WARNING! All changes made in this file will be lost!
*****************************************************************************/

#include "../../../../../android/DWGC_Mobile/udpclient.h"
#include <QtNetwork/QSslError>
#include <QtCore/qmetatype.h>

#include <QtCore/qtmochelpers.h>

#include <memory>


#include <QtCore/qxptype_traits.h>
#if !defined(Q_MOC_OUTPUT_REVISION)
#error "The header file 'udpclient.h' doesn't include <QObject>."
#elif Q_MOC_OUTPUT_REVISION != 69
#error "This file was generated using the moc from 6.10.3. It"
#error "cannot be used with the include files from this version of Qt."
#error "(The moc has changed too much.)"
#endif

#ifndef Q_CONSTINIT
#define Q_CONSTINIT
#endif

QT_WARNING_PUSH
QT_WARNING_DISABLE_DEPRECATED
QT_WARNING_DISABLE_GCC("-Wuseless-cast")
namespace {
struct qt_meta_tag_ZN9UdpClientE_t {};
} // unnamed namespace

template <> constexpr inline auto UdpClient::qt_create_metaobjectdata<qt_meta_tag_ZN9UdpClientE_t>()
{
    namespace QMC = QtMocConstants;
    QtMocHelpers::StringRefStorage qt_stringData {
        "UdpClient",
        "stateChanged",
        "",
        "logChanged",
        "axesChanged",
        "paramsChanged",
        "rttChanged",
        "rttStatsChanged",
        "rawChanged",
        "calibrationFinished",
        "cmd",
        "result",
        "configChanged",
        "otaChanged",
        "firmwareChanged",
        "onReadyRead",
        "onPoll",
        "onWatchdog",
        "start",
        "ip",
        "stop",
        "refresh",
        "setDeadzone",
        "mv",
        "setMode",
        "mode",
        "setProfile",
        "n",
        "resetRttStats",
        "exportRttCsv",
        "setRawPolling",
        "on",
        "refreshRaw",
        "resetExtremes",
        "applyCalibration",
        "zeroCalibration",
        "backupConfig",
        "restoreConfig",
        "refreshFirmwareFiles",
        "startFirmwareUpgrade",
        "fileName",
        "connected",
        "status",
        "logText",
        "x",
        "y",
        "x2",
        "y2",
        "trig",
        "buttons",
        "railMv",
        "deadzone",
        "profile",
        "fwVer",
        "rttMs",
        "rttCount",
        "rttMin",
        "rttP50",
        "rttP95",
        "rttMax",
        "rawLx",
        "rawLy",
        "rawRx",
        "rawRy",
        "rawTrig",
        "configStatus",
        "configBusy",
        "otaStatus",
        "otaProgress",
        "otaBusy",
        "firmwareFiles",
        "firmwareDir"
    };

    QtMocHelpers::UintData qt_methods {
        // Signal 'stateChanged'
        QtMocHelpers::SignalData<void()>(1, 2, QMC::AccessPublic, QMetaType::Void),
        // Signal 'logChanged'
        QtMocHelpers::SignalData<void()>(3, 2, QMC::AccessPublic, QMetaType::Void),
        // Signal 'axesChanged'
        QtMocHelpers::SignalData<void()>(4, 2, QMC::AccessPublic, QMetaType::Void),
        // Signal 'paramsChanged'
        QtMocHelpers::SignalData<void()>(5, 2, QMC::AccessPublic, QMetaType::Void),
        // Signal 'rttChanged'
        QtMocHelpers::SignalData<void()>(6, 2, QMC::AccessPublic, QMetaType::Void),
        // Signal 'rttStatsChanged'
        QtMocHelpers::SignalData<void()>(7, 2, QMC::AccessPublic, QMetaType::Void),
        // Signal 'rawChanged'
        QtMocHelpers::SignalData<void()>(8, 2, QMC::AccessPublic, QMetaType::Void),
        // Signal 'calibrationFinished'
        QtMocHelpers::SignalData<void(int, int)>(9, 2, QMC::AccessPublic, QMetaType::Void, {{
            { QMetaType::Int, 10 }, { QMetaType::Int, 11 },
        }}),
        // Signal 'configChanged'
        QtMocHelpers::SignalData<void()>(12, 2, QMC::AccessPublic, QMetaType::Void),
        // Signal 'otaChanged'
        QtMocHelpers::SignalData<void()>(13, 2, QMC::AccessPublic, QMetaType::Void),
        // Signal 'firmwareChanged'
        QtMocHelpers::SignalData<void()>(14, 2, QMC::AccessPublic, QMetaType::Void),
        // Slot 'onReadyRead'
        QtMocHelpers::SlotData<void()>(15, 2, QMC::AccessPrivate, QMetaType::Void),
        // Slot 'onPoll'
        QtMocHelpers::SlotData<void()>(16, 2, QMC::AccessPrivate, QMetaType::Void),
        // Slot 'onWatchdog'
        QtMocHelpers::SlotData<void()>(17, 2, QMC::AccessPrivate, QMetaType::Void),
        // Method 'start'
        QtMocHelpers::MethodData<void(const QString &)>(18, 2, QMC::AccessPublic, QMetaType::Void, {{
            { QMetaType::QString, 19 },
        }}),
        // Method 'stop'
        QtMocHelpers::MethodData<void()>(20, 2, QMC::AccessPublic, QMetaType::Void),
        // Method 'refresh'
        QtMocHelpers::MethodData<void()>(21, 2, QMC::AccessPublic, QMetaType::Void),
        // Method 'setDeadzone'
        QtMocHelpers::MethodData<void(int)>(22, 2, QMC::AccessPublic, QMetaType::Void, {{
            { QMetaType::Int, 23 },
        }}),
        // Method 'setMode'
        QtMocHelpers::MethodData<void(int)>(24, 2, QMC::AccessPublic, QMetaType::Void, {{
            { QMetaType::Int, 25 },
        }}),
        // Method 'setProfile'
        QtMocHelpers::MethodData<void(int)>(26, 2, QMC::AccessPublic, QMetaType::Void, {{
            { QMetaType::Int, 27 },
        }}),
        // Method 'resetRttStats'
        QtMocHelpers::MethodData<void()>(28, 2, QMC::AccessPublic, QMetaType::Void),
        // Method 'exportRttCsv'
        QtMocHelpers::MethodData<void()>(29, 2, QMC::AccessPublic, QMetaType::Void),
        // Method 'setRawPolling'
        QtMocHelpers::MethodData<void(bool)>(30, 2, QMC::AccessPublic, QMetaType::Void, {{
            { QMetaType::Bool, 31 },
        }}),
        // Method 'refreshRaw'
        QtMocHelpers::MethodData<void()>(32, 2, QMC::AccessPublic, QMetaType::Void),
        // Method 'resetExtremes'
        QtMocHelpers::MethodData<void()>(33, 2, QMC::AccessPublic, QMetaType::Void),
        // Method 'applyCalibration'
        QtMocHelpers::MethodData<void()>(34, 2, QMC::AccessPublic, QMetaType::Void),
        // Method 'zeroCalibration'
        QtMocHelpers::MethodData<void()>(35, 2, QMC::AccessPublic, QMetaType::Void),
        // Method 'backupConfig'
        QtMocHelpers::MethodData<void()>(36, 2, QMC::AccessPublic, QMetaType::Void),
        // Method 'restoreConfig'
        QtMocHelpers::MethodData<void()>(37, 2, QMC::AccessPublic, QMetaType::Void),
        // Method 'refreshFirmwareFiles'
        QtMocHelpers::MethodData<void()>(38, 2, QMC::AccessPublic, QMetaType::Void),
        // Method 'startFirmwareUpgrade'
        QtMocHelpers::MethodData<void(const QString &)>(39, 2, QMC::AccessPublic, QMetaType::Void, {{
            { QMetaType::QString, 40 },
        }}),
    };
    QtMocHelpers::UintData qt_properties {
        // property 'connected'
        QtMocHelpers::PropertyData<bool>(41, QMetaType::Bool, QMC::DefaultPropertyFlags, 0),
        // property 'status'
        QtMocHelpers::PropertyData<QString>(42, QMetaType::QString, QMC::DefaultPropertyFlags, 0),
        // property 'logText'
        QtMocHelpers::PropertyData<QString>(43, QMetaType::QString, QMC::DefaultPropertyFlags, 1),
        // property 'x'
        QtMocHelpers::PropertyData<int>(44, QMetaType::Int, QMC::DefaultPropertyFlags, 2),
        // property 'y'
        QtMocHelpers::PropertyData<int>(45, QMetaType::Int, QMC::DefaultPropertyFlags, 2),
        // property 'x2'
        QtMocHelpers::PropertyData<int>(46, QMetaType::Int, QMC::DefaultPropertyFlags, 2),
        // property 'y2'
        QtMocHelpers::PropertyData<int>(47, QMetaType::Int, QMC::DefaultPropertyFlags, 2),
        // property 'trig'
        QtMocHelpers::PropertyData<int>(48, QMetaType::Int, QMC::DefaultPropertyFlags, 2),
        // property 'buttons'
        QtMocHelpers::PropertyData<int>(49, QMetaType::Int, QMC::DefaultPropertyFlags, 2),
        // property 'railMv'
        QtMocHelpers::PropertyData<int>(50, QMetaType::Int, QMC::DefaultPropertyFlags, 3),
        // property 'deadzone'
        QtMocHelpers::PropertyData<int>(51, QMetaType::Int, QMC::DefaultPropertyFlags, 3),
        // property 'mode'
        QtMocHelpers::PropertyData<int>(25, QMetaType::Int, QMC::DefaultPropertyFlags, 3),
        // property 'profile'
        QtMocHelpers::PropertyData<int>(52, QMetaType::Int, QMC::DefaultPropertyFlags, 3),
        // property 'fwVer'
        QtMocHelpers::PropertyData<int>(53, QMetaType::Int, QMC::DefaultPropertyFlags, 3),
        // property 'rttMs'
        QtMocHelpers::PropertyData<int>(54, QMetaType::Int, QMC::DefaultPropertyFlags, 4),
        // property 'rttCount'
        QtMocHelpers::PropertyData<int>(55, QMetaType::Int, QMC::DefaultPropertyFlags, 5),
        // property 'rttMin'
        QtMocHelpers::PropertyData<int>(56, QMetaType::Int, QMC::DefaultPropertyFlags, 5),
        // property 'rttP50'
        QtMocHelpers::PropertyData<int>(57, QMetaType::Int, QMC::DefaultPropertyFlags, 5),
        // property 'rttP95'
        QtMocHelpers::PropertyData<int>(58, QMetaType::Int, QMC::DefaultPropertyFlags, 5),
        // property 'rttMax'
        QtMocHelpers::PropertyData<int>(59, QMetaType::Int, QMC::DefaultPropertyFlags, 5),
        // property 'rawLx'
        QtMocHelpers::PropertyData<int>(60, QMetaType::Int, QMC::DefaultPropertyFlags, 6),
        // property 'rawLy'
        QtMocHelpers::PropertyData<int>(61, QMetaType::Int, QMC::DefaultPropertyFlags, 6),
        // property 'rawRx'
        QtMocHelpers::PropertyData<int>(62, QMetaType::Int, QMC::DefaultPropertyFlags, 6),
        // property 'rawRy'
        QtMocHelpers::PropertyData<int>(63, QMetaType::Int, QMC::DefaultPropertyFlags, 6),
        // property 'rawTrig'
        QtMocHelpers::PropertyData<int>(64, QMetaType::Int, QMC::DefaultPropertyFlags, 6),
        // property 'configStatus'
        QtMocHelpers::PropertyData<QString>(65, QMetaType::QString, QMC::DefaultPropertyFlags, 8),
        // property 'configBusy'
        QtMocHelpers::PropertyData<bool>(66, QMetaType::Bool, QMC::DefaultPropertyFlags, 8),
        // property 'otaStatus'
        QtMocHelpers::PropertyData<QString>(67, QMetaType::QString, QMC::DefaultPropertyFlags, 9),
        // property 'otaProgress'
        QtMocHelpers::PropertyData<double>(68, QMetaType::Double, QMC::DefaultPropertyFlags, 9),
        // property 'otaBusy'
        QtMocHelpers::PropertyData<bool>(69, QMetaType::Bool, QMC::DefaultPropertyFlags, 9),
        // property 'firmwareFiles'
        QtMocHelpers::PropertyData<QStringList>(70, QMetaType::QStringList, QMC::DefaultPropertyFlags, 10),
        // property 'firmwareDir'
        QtMocHelpers::PropertyData<QString>(71, QMetaType::QString, QMC::DefaultPropertyFlags, 10),
    };
    QtMocHelpers::UintData qt_enums {
    };
    return QtMocHelpers::metaObjectData<UdpClient, qt_meta_tag_ZN9UdpClientE_t>(QMC::MetaObjectFlag{}, qt_stringData,
            qt_methods, qt_properties, qt_enums);
}
Q_CONSTINIT const QMetaObject UdpClient::staticMetaObject = { {
    QMetaObject::SuperData::link<QObject::staticMetaObject>(),
    qt_staticMetaObjectStaticContent<qt_meta_tag_ZN9UdpClientE_t>.stringdata,
    qt_staticMetaObjectStaticContent<qt_meta_tag_ZN9UdpClientE_t>.data,
    qt_static_metacall,
    nullptr,
    qt_staticMetaObjectRelocatingContent<qt_meta_tag_ZN9UdpClientE_t>.metaTypes,
    nullptr
} };

void UdpClient::qt_static_metacall(QObject *_o, QMetaObject::Call _c, int _id, void **_a)
{
    auto *_t = static_cast<UdpClient *>(_o);
    if (_c == QMetaObject::InvokeMetaMethod) {
        switch (_id) {
        case 0: _t->stateChanged(); break;
        case 1: _t->logChanged(); break;
        case 2: _t->axesChanged(); break;
        case 3: _t->paramsChanged(); break;
        case 4: _t->rttChanged(); break;
        case 5: _t->rttStatsChanged(); break;
        case 6: _t->rawChanged(); break;
        case 7: _t->calibrationFinished((*reinterpret_cast<std::add_pointer_t<int>>(_a[1])),(*reinterpret_cast<std::add_pointer_t<int>>(_a[2]))); break;
        case 8: _t->configChanged(); break;
        case 9: _t->otaChanged(); break;
        case 10: _t->firmwareChanged(); break;
        case 11: _t->onReadyRead(); break;
        case 12: _t->onPoll(); break;
        case 13: _t->onWatchdog(); break;
        case 14: _t->start((*reinterpret_cast<std::add_pointer_t<QString>>(_a[1]))); break;
        case 15: _t->stop(); break;
        case 16: _t->refresh(); break;
        case 17: _t->setDeadzone((*reinterpret_cast<std::add_pointer_t<int>>(_a[1]))); break;
        case 18: _t->setMode((*reinterpret_cast<std::add_pointer_t<int>>(_a[1]))); break;
        case 19: _t->setProfile((*reinterpret_cast<std::add_pointer_t<int>>(_a[1]))); break;
        case 20: _t->resetRttStats(); break;
        case 21: _t->exportRttCsv(); break;
        case 22: _t->setRawPolling((*reinterpret_cast<std::add_pointer_t<bool>>(_a[1]))); break;
        case 23: _t->refreshRaw(); break;
        case 24: _t->resetExtremes(); break;
        case 25: _t->applyCalibration(); break;
        case 26: _t->zeroCalibration(); break;
        case 27: _t->backupConfig(); break;
        case 28: _t->restoreConfig(); break;
        case 29: _t->refreshFirmwareFiles(); break;
        case 30: _t->startFirmwareUpgrade((*reinterpret_cast<std::add_pointer_t<QString>>(_a[1]))); break;
        default: ;
        }
    }
    if (_c == QMetaObject::IndexOfMethod) {
        if (QtMocHelpers::indexOfMethod<void (UdpClient::*)()>(_a, &UdpClient::stateChanged, 0))
            return;
        if (QtMocHelpers::indexOfMethod<void (UdpClient::*)()>(_a, &UdpClient::logChanged, 1))
            return;
        if (QtMocHelpers::indexOfMethod<void (UdpClient::*)()>(_a, &UdpClient::axesChanged, 2))
            return;
        if (QtMocHelpers::indexOfMethod<void (UdpClient::*)()>(_a, &UdpClient::paramsChanged, 3))
            return;
        if (QtMocHelpers::indexOfMethod<void (UdpClient::*)()>(_a, &UdpClient::rttChanged, 4))
            return;
        if (QtMocHelpers::indexOfMethod<void (UdpClient::*)()>(_a, &UdpClient::rttStatsChanged, 5))
            return;
        if (QtMocHelpers::indexOfMethod<void (UdpClient::*)()>(_a, &UdpClient::rawChanged, 6))
            return;
        if (QtMocHelpers::indexOfMethod<void (UdpClient::*)(int , int )>(_a, &UdpClient::calibrationFinished, 7))
            return;
        if (QtMocHelpers::indexOfMethod<void (UdpClient::*)()>(_a, &UdpClient::configChanged, 8))
            return;
        if (QtMocHelpers::indexOfMethod<void (UdpClient::*)()>(_a, &UdpClient::otaChanged, 9))
            return;
        if (QtMocHelpers::indexOfMethod<void (UdpClient::*)()>(_a, &UdpClient::firmwareChanged, 10))
            return;
    }
    if (_c == QMetaObject::ReadProperty) {
        void *_v = _a[0];
        switch (_id) {
        case 0: *reinterpret_cast<bool*>(_v) = _t->connected(); break;
        case 1: *reinterpret_cast<QString*>(_v) = _t->status(); break;
        case 2: *reinterpret_cast<QString*>(_v) = _t->logText(); break;
        case 3: *reinterpret_cast<int*>(_v) = _t->x(); break;
        case 4: *reinterpret_cast<int*>(_v) = _t->y(); break;
        case 5: *reinterpret_cast<int*>(_v) = _t->x2(); break;
        case 6: *reinterpret_cast<int*>(_v) = _t->y2(); break;
        case 7: *reinterpret_cast<int*>(_v) = _t->trig(); break;
        case 8: *reinterpret_cast<int*>(_v) = _t->buttons(); break;
        case 9: *reinterpret_cast<int*>(_v) = _t->railMv(); break;
        case 10: *reinterpret_cast<int*>(_v) = _t->deadzone(); break;
        case 11: *reinterpret_cast<int*>(_v) = _t->mode(); break;
        case 12: *reinterpret_cast<int*>(_v) = _t->profile(); break;
        case 13: *reinterpret_cast<int*>(_v) = _t->fwVer(); break;
        case 14: *reinterpret_cast<int*>(_v) = _t->rttMs(); break;
        case 15: *reinterpret_cast<int*>(_v) = _t->rttCount(); break;
        case 16: *reinterpret_cast<int*>(_v) = _t->rttMin(); break;
        case 17: *reinterpret_cast<int*>(_v) = _t->rttP50(); break;
        case 18: *reinterpret_cast<int*>(_v) = _t->rttP95(); break;
        case 19: *reinterpret_cast<int*>(_v) = _t->rttMax(); break;
        case 20: *reinterpret_cast<int*>(_v) = _t->rawLx(); break;
        case 21: *reinterpret_cast<int*>(_v) = _t->rawLy(); break;
        case 22: *reinterpret_cast<int*>(_v) = _t->rawRx(); break;
        case 23: *reinterpret_cast<int*>(_v) = _t->rawRy(); break;
        case 24: *reinterpret_cast<int*>(_v) = _t->rawTrig(); break;
        case 25: *reinterpret_cast<QString*>(_v) = _t->configStatus(); break;
        case 26: *reinterpret_cast<bool*>(_v) = _t->configBusy(); break;
        case 27: *reinterpret_cast<QString*>(_v) = _t->otaStatus(); break;
        case 28: *reinterpret_cast<double*>(_v) = _t->otaProgress(); break;
        case 29: *reinterpret_cast<bool*>(_v) = _t->otaBusy(); break;
        case 30: *reinterpret_cast<QStringList*>(_v) = _t->firmwareFiles(); break;
        case 31: *reinterpret_cast<QString*>(_v) = _t->firmwareDir(); break;
        default: break;
        }
    }
}

const QMetaObject *UdpClient::metaObject() const
{
    return QObject::d_ptr->metaObject ? QObject::d_ptr->dynamicMetaObject() : &staticMetaObject;
}

void *UdpClient::qt_metacast(const char *_clname)
{
    if (!_clname) return nullptr;
    if (!strcmp(_clname, qt_staticMetaObjectStaticContent<qt_meta_tag_ZN9UdpClientE_t>.strings))
        return static_cast<void*>(this);
    return QObject::qt_metacast(_clname);
}

int UdpClient::qt_metacall(QMetaObject::Call _c, int _id, void **_a)
{
    _id = QObject::qt_metacall(_c, _id, _a);
    if (_id < 0)
        return _id;
    if (_c == QMetaObject::InvokeMetaMethod) {
        if (_id < 31)
            qt_static_metacall(this, _c, _id, _a);
        _id -= 31;
    }
    if (_c == QMetaObject::RegisterMethodArgumentMetaType) {
        if (_id < 31)
            *reinterpret_cast<QMetaType *>(_a[0]) = QMetaType();
        _id -= 31;
    }
    if (_c == QMetaObject::ReadProperty || _c == QMetaObject::WriteProperty
            || _c == QMetaObject::ResetProperty || _c == QMetaObject::BindableProperty
            || _c == QMetaObject::RegisterPropertyMetaType) {
        qt_static_metacall(this, _c, _id, _a);
        _id -= 32;
    }
    return _id;
}

// SIGNAL 0
void UdpClient::stateChanged()
{
    QMetaObject::activate(this, &staticMetaObject, 0, nullptr);
}

// SIGNAL 1
void UdpClient::logChanged()
{
    QMetaObject::activate(this, &staticMetaObject, 1, nullptr);
}

// SIGNAL 2
void UdpClient::axesChanged()
{
    QMetaObject::activate(this, &staticMetaObject, 2, nullptr);
}

// SIGNAL 3
void UdpClient::paramsChanged()
{
    QMetaObject::activate(this, &staticMetaObject, 3, nullptr);
}

// SIGNAL 4
void UdpClient::rttChanged()
{
    QMetaObject::activate(this, &staticMetaObject, 4, nullptr);
}

// SIGNAL 5
void UdpClient::rttStatsChanged()
{
    QMetaObject::activate(this, &staticMetaObject, 5, nullptr);
}

// SIGNAL 6
void UdpClient::rawChanged()
{
    QMetaObject::activate(this, &staticMetaObject, 6, nullptr);
}

// SIGNAL 7
void UdpClient::calibrationFinished(int _t1, int _t2)
{
    QMetaObject::activate<void>(this, &staticMetaObject, 7, nullptr, _t1, _t2);
}

// SIGNAL 8
void UdpClient::configChanged()
{
    QMetaObject::activate(this, &staticMetaObject, 8, nullptr);
}

// SIGNAL 9
void UdpClient::otaChanged()
{
    QMetaObject::activate(this, &staticMetaObject, 9, nullptr);
}

// SIGNAL 10
void UdpClient::firmwareChanged()
{
    QMetaObject::activate(this, &staticMetaObject, 10, nullptr);
}
QT_WARNING_POP
