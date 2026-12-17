import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: win
    width: Math.min(400, Screen.width)
    height: Math.min(860, Screen.height)
    minimumWidth: 340
    minimumHeight: 640
    visible: true
    title: "DWGC 摇杆"
    color: "#080C12"

    readonly property color accent: "#35E0A1"
    readonly property color accent2: "#4EA8FF"
    readonly property color cardBg: "#111823"
    readonly property color cardLine: "#1F2C3C"
    readonly property color textMain: "#E8F1FA"
    readonly property color textDim: "#7D8EA3"
    // 死区滑条相对设备当前值是否有未应用的改动（决定「应用」按钮是否可点）
    property bool dzPending: false

    function modeName(m) {
        return m === 1 ? "仅 HID" : (m === 2 ? "仅 UDP" : "双模")
    }
    function profileName(n) {
        return n === 1 ? "竞速" : n === 2 ? "精准" : n === 3 ? "格斗" : n === 4 ? "自定义" : "未归档"
    }
    function fwText(v) {
        if (v <= 0) return "—"
        return "v" + Math.floor(v / 100) + "." + (v % 100 < 10 ? "0" : "") + (v % 100)
    }
    function hex2(v) {
        var s = Number(v).toString(16).toUpperCase()
        return s.length < 2 ? "0" + s : s
    }

    // 进入应用即自动握手：开机到看到轴值不超过 5 s（任务书 M32 判据）。
    Component.onCompleted: link.start(ipField.text)

    ScrollView {
        anchors.fill: parent
        clip: true
        contentWidth: parent.width

        ColumnLayout {
            width: win.width
            spacing: 12

            // —— 顶栏 ——
            RowLayout {
                Layout.margins: 14
                Layout.topMargin: 18
                Layout.fillWidth: true
                spacing: 10

                Rectangle {
                    width: 42; height: 42; radius: 12
                    color: "#12352A"
                    border.color: win.accent
                    border.width: 1
                    Text {
                        anchors.centerIn: parent
                        text: "D"
                        color: win.accent
                        font.pixelSize: 22
                        font.bold: true
                    }
                }
                ColumnLayout {
                    spacing: 1
                    Text {
                        text: "DWGC 无线体感摇杆"
                        color: win.textMain
                        font.pixelSize: 17
                        font.bold: true
                    }
                    Text {
                        text: "手机端 · Qt Quick / UDP 4210"
                        color: win.textDim
                        font.pixelSize: 11
                    }
                }
                Item { Layout.fillWidth: true }
                Rectangle {
                    width: 10; height: 10; radius: 5
                    color: link.connected ? win.accent : "#FF6B6B"
                    SequentialAnimation on opacity {
                        running: !link.connected
                        loops: Animation.Infinite
                        NumberAnimation { to: 0.25; duration: 700 }
                        NumberAnimation { to: 1.0; duration: 700 }
                    }
                }
            }

            // —— 连接卡 ——
            Rectangle {
                Layout.fillWidth: true
                Layout.leftMargin: 14
                Layout.rightMargin: 14
                implicitHeight: connCol.implicitHeight + 24
                radius: 16
                color: win.cardBg
                border.color: win.cardLine

                ColumnLayout {
                    id: connCol
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        TextField {
                            id: ipField
                            Layout.fillWidth: true
                            text: "192.168.4.1"
                            placeholderText: "设备 IP"
                            color: win.textMain
                            font.pixelSize: 15
                            selectByMouse: true
                            inputMethodHints: Qt.ImhPreferNumbers
                            background: Rectangle {
                                radius: 10
                                color: "#0A1018"
                                border.color: ipField.activeFocus ? win.accent : win.cardLine
                            }
                        }
                        Button {
                            text: link.connected ? "断开" : "连接"
                            Layout.preferredWidth: 78
                            Layout.preferredHeight: 42
                            onClicked: {
                                if (link.connected) link.stop()
                                else link.start(ipField.text)
                            }
                            background: Rectangle {
                                radius: 10
                                color: parent.down ? "#1E9E72" : (link.connected ? "#243244" : win.accent)
                            }
                            contentItem: Text {
                                text: parent.text
                                color: link.connected ? win.textMain : "#04140D"
                                font.bold: true
                                font.pixelSize: 14
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        Text {
                            text: link.status
                            color: link.connected ? win.accent : win.textDim
                            font.pixelSize: 12
                            Layout.fillWidth: true
                            elide: Text.ElideRight
                        }
                        Text {
                            text: link.rttMs >= 0 ? (link.rttMs + " ms") : ""
                            color: win.accent2
                            font.pixelSize: 12
                            font.bold: true
                        }
                    }

                    // RTT 统计（M32 验收：100 次样本 P95 ≤ 200 ms）
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        Text {
                            Layout.fillWidth: true
                            text: link.rttCount > 0
                                  ? ("n=" + link.rttCount + "  min " + link.rttMin + "  P50 " + link.rttP50
                                     + "  P95 " + link.rttP95 + "  max " + link.rttMax + " ms")
                                  : "RTT 统计：暂无样本"
                            color: link.rttP95 > 200 ? "#FF9F43" : win.textDim
                            font.pixelSize: 10
                            font.family: "Consolas"
                            elide: Text.ElideRight
                        }
                        Button {
                            text: "清零"
                            Layout.preferredHeight: 24
                            Layout.preferredWidth: 40
                            onClicked: link.resetRttStats()
                            background: Rectangle { radius: 6; color: "#0A1018"; border.color: win.cardLine }
                            contentItem: Text {
                                text: parent.text; color: win.textDim; font.pixelSize: 10
                                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                            }
                        }
                        Button {
                            text: "导出"
                            Layout.preferredHeight: 24
                            Layout.preferredWidth: 40
                            onClicked: link.exportRttCsv()
                            background: Rectangle { radius: 6; color: "#0A1018"; border.color: win.cardLine }
                            contentItem: Text {
                                text: parent.text; color: win.accent2; font.pixelSize: 10
                                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                            }
                        }
                    }
                }
            }

            // —— 实时输入卡 ——
            Rectangle {
                Layout.fillWidth: true
                Layout.leftMargin: 14
                Layout.rightMargin: 14
                implicitHeight: inputCol.implicitHeight + 24
                radius: 16
                color: win.cardBg
                border.color: win.cardLine

                ColumnLayout {
                    id: inputCol
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 8

                    RowLayout {
                        Text { text: "实时输入"; color: win.textMain; font.pixelSize: 14; font.bold: true }
                        Item { Layout.fillWidth: true }
                        Text {
                            text: "0x" + hex2(link.buttons)
                            color: win.textDim
                            font.family: "Consolas"
                            font.pixelSize: 11
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.alignment: Qt.AlignHCenter
                        spacing: 12

                        ColumnLayout {
                            spacing: 4
                            Item {
                                width: 132; height: 132
                                Rectangle {
                                    anchors.fill: parent
                                    radius: width / 2
                                    color: "#0A1018"
                                    border.color: "#25384C"
                                    border.width: 1
                                }
                                Rectangle {
                                    width: 26; height: 26; radius: 13
                                    color: win.accent
                                    x: parent.width / 2 - width / 2 + (link.x / 2000.0) * (parent.width / 2 - 20)
                                    y: parent.height / 2 - height / 2 - (link.y / 2000.0) * (parent.height / 2 - 20)
                                }
                                Text {
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    y: parent.height / 2 + 8
                                    text: "L"
                                    color: "#40536A"
                                    font.pixelSize: 12
                                }
                            }
                            Text {
                                Layout.alignment: Qt.AlignHCenter
                                text: "X " + link.x + "   Y " + link.y
                                color: win.textDim
                                font.pixelSize: 10
                                font.family: "Consolas"
                            }
                        }

                        ColumnLayout {
                            spacing: 4
                            Item {
                                width: 132; height: 132
                                Rectangle {
                                    anchors.fill: parent
                                    radius: width / 2
                                    color: "#0A1018"
                                    border.color: "#25384C"
                                    border.width: 1
                                }
                                Rectangle {
                                    width: 26; height: 26; radius: 13
                                    color: win.accent2
                                    x: parent.width / 2 - width / 2 + (link.x2 / 2000.0) * (parent.width / 2 - 20)
                                    y: parent.height / 2 - height / 2 - (link.y2 / 2000.0) * (parent.height / 2 - 20)
                                }
                                Text {
                                    anchors.horizontalCenter: parent.horizontalCenter
                                    y: parent.height / 2 + 8
                                    text: "R"
                                    color: "#40536A"
                                    font.pixelSize: 12
                                }
                            }
                            Text {
                                Layout.alignment: Qt.AlignHCenter
                                text: "X " + link.x2 + "   Y " + link.y2
                                color: win.textDim
                                font.pixelSize: 10
                                font.family: "Consolas"
                            }
                        }
                    }

                    // 扳机
                    RowLayout {
                        Layout.fillWidth: true
                        Layout.topMargin: 2
                        Text { text: "扳机"; color: win.textDim; font.pixelSize: 12; Layout.preferredWidth: 34 }
                        Rectangle {
                            Layout.fillWidth: true
                            height: 10
                            radius: 5
                            color: "#0A1018"
                            Rectangle {
                                height: parent.height
                                radius: 5
                                width: Math.max(4, parent.width * Math.abs(link.trig) / 1000.0)
                                x: link.trig >= 0 ? parent.width / 2 : parent.width / 2 - width
                                color: link.trig >= 0 ? win.accent : win.accent2
                            }
                            Rectangle {
                                width: 2; height: 14; radius: 1
                                x: parent.width / 2 - 1
                                y: -2
                                color: "#526981"
                            }
                        }
                        Text {
                            text: link.trig
                            color: win.textMain
                            font.pixelSize: 12
                            font.family: "Consolas"
                            Layout.preferredWidth: 46
                            horizontalAlignment: Text.AlignRight
                        }
                    }
                }
            }

            // —— 参数卡 ——
            Rectangle {
                Layout.fillWidth: true
                Layout.leftMargin: 14
                Layout.rightMargin: 14
                implicitHeight: paramCol.implicitHeight + 24
                radius: 16
                color: win.cardBg
                border.color: win.cardLine

                ColumnLayout {
                    id: paramCol
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 10

                    RowLayout {
                        Text { text: "设备参数"; color: win.textMain; font.pixelSize: 14; font.bold: true }
                        Item { Layout.fillWidth: true }
                        Text {
                            text: fwText(link.fwVer) + " · " + (link.railMv > 0 ? (link.railMv / 1000).toFixed(2) + " V" : "—")
                            color: win.textDim
                            font.pixelSize: 11
                            font.family: "Consolas"
                        }
                    }

                    // 死区（可调 10–400 mV，固件 handleParamReq 的边界）
                    // 注意：Slider 不能用 `value: link.deadzone` 绑定——用户一拖，绑定就被打断，
                    // 之后切档案/设备回读都不会再更新（v0.1.1 的「死区显示不正常」根源）。
                    // 改成由 syncFromDevice() 在设备值变化时显式同步。
                    RowLayout {
                        Layout.fillWidth: true
                        ColumnLayout {
                            spacing: 0
                            Layout.preferredWidth: 60
                            Text { text: "摇杆死区"; color: win.textDim; font.pixelSize: 12 }
                            Text { text: "10–400 mV"; color: "#526981"; font.pixelSize: 9 }
                        }
                        Slider {
                            id: dz
                            Layout.fillWidth: true
                            from: 10; to: 400; stepSize: 1
                            function syncFromDevice() {
                                var d = link.deadzone > 0 ? link.deadzone : 75
                                value = Math.max(10, Math.min(400, d))
                            }
                            Component.onCompleted: syncFromDevice()
                            onMoved: dzPending = true
                            onPressedChanged: if (!pressed) dzPending = Math.abs(Math.round(value) - link.deadzone) > 0
                        }
                        Text {
                            id: dzLabel
                            text: Math.round(dz.value) + " mV"
                            color: dzPending ? win.accent2 : win.textMain
                            font.pixelSize: 12
                            font.family: "Consolas"
                            Layout.preferredWidth: 62
                            horizontalAlignment: Text.AlignRight
                        }
                        Button {
                            text: "应用"
                            enabled: dzPending && link.connected
                            Layout.preferredWidth: 54
                            Layout.preferredHeight: 30
                            opacity: enabled ? 1.0 : 0.45
                            onClicked: {
                                win.dzPending = false
                                link.setDeadzone(Math.round(dz.value))
                            }
                            background: Rectangle { radius: 8; color: parent.down ? "#1E9E72" : "#1B4A3A" }
                            contentItem: Text {
                                text: parent.text; color: win.accent; font.pixelSize: 12
                                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                            }
                        }
                    }

                    Connections {
                        target: link
                        function onParamsChanged() {
                            // v0.1.4：周期回读不能覆盖用户正在拖或尚未应用的死区改动，
                            // 否则每 5 s 刷新会把滑条拉回设备旧值。
                            if (!dz.pressed && !win.dzPending)
                                dz.syncFromDevice()
                        }
                    }

                    // 输出模式
                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: "输出模式"; color: win.textDim; font.pixelSize: 12; Layout.preferredWidth: 60 }
                        Repeater {
                            model: ["双模", "HID", "UDP"]
                            delegate: Button {
                                required property string modelData
                                required property int index
                                Layout.fillWidth: true
                                Layout.preferredHeight: 32
                                text: modelData
                                onClicked: link.setMode(index)
                                background: Rectangle {
                                    radius: 8
                                    color: link.mode === index ? "#1B4A3A" : "#0A1018"
                                    border.color: link.mode === index ? win.accent : win.cardLine
                                }
                                contentItem: Text {
                                    text: parent.text
                                    color: link.mode === index ? win.accent : win.textDim
                                    font.pixelSize: 12
                                    horizontalAlignment: Text.AlignHCenter
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                    }

                    // 四套档案
                    RowLayout {
                        Layout.fillWidth: true
                        Text { text: "档案"; color: win.textDim; font.pixelSize: 12; Layout.preferredWidth: 60 }
                        Repeater {
                            model: ["1 竞速", "2 精准", "3 格斗", "4 自定义"]
                            delegate: Button {
                                required property string modelData
                                required property int index
                                Layout.fillWidth: true
                                Layout.preferredHeight: 34
                                onClicked: {
                                    // 切档案时丢弃未应用的滑条拖动，等新档案参数回读后再同步。
                                    win.dzPending = false
                                    dz.syncFromDevice()
                                    link.setProfile(index + 1)
                                }
                                background: Rectangle {
                                    radius: 8
                                    color: link.profile === index + 1 ? "#16344F" : "#0A1018"
                                    border.color: link.profile === index + 1 ? win.accent2 : win.cardLine
                                }
                                contentItem: Text {
                                    text: modelData
                                    color: link.profile === index + 1 ? win.accent2 : win.textDim
                                    font.pixelSize: 11
                                    horizontalAlignment: Text.AlignHCenter
                                    verticalAlignment: Text.AlignVCenter
                                }
                            }
                        }
                    }

                    Text {
                        text: "当前：" + profileName(link.profile) + " · 模式：" + modeName(link.mode)
                        color: win.textDim
                        font.pixelSize: 11
                    }
                }
            }

            // —— 日志卡 ——
            Rectangle {
                Layout.fillWidth: true
                Layout.leftMargin: 14
                Layout.rightMargin: 14
                Layout.bottomMargin: 18
                implicitHeight: 128
                radius: 16
                color: win.cardBg
                border.color: win.cardLine

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 6
                    RowLayout {
                        Text { text: "链路日志"; color: win.textMain; font.pixelSize: 13; font.bold: true }
                        Item { Layout.fillWidth: true }
                        Button {
                            text: "刷新参数"
                            Layout.preferredHeight: 28
                            onClicked: link.refresh()
                            background: Rectangle { radius: 7; color: "#0A1018"; border.color: win.cardLine }
                            contentItem: Text {
                                text: parent.text; color: win.accent2; font.pixelSize: 11
                                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                            }
                        }
                    }
                    Flickable {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 78
                        clip: true
                        contentHeight: logText.implicitHeight
                        ScrollBar.vertical: ScrollBar {}
                        Text {
                            id: logText
                            width: parent.width
                            text: link.logText
                            color: "#8FB3C9"
                            font.family: "Consolas"
                            font.pixelSize: 10
                            wrapMode: Text.Wrap
                        }
                    }
                }
            }

            Item { Layout.preferredHeight: 4 }
        }
    }
}