import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

// DWGC 手机端 v0.1.10：底部四页签（监控 / 调参 / 工具 / 日志）+ 固定顶栏状态胶囊；修扳机双向条溢出（|trig|>500 冲出显示槽）。
// 只改界面与交互；link 的属性、信号、可调用函数与 v0.1.8 完全一致。
ApplicationWindow {
    id: win
    width: Math.min(400, Screen.width)
    height: Math.min(860, Screen.height)
    minimumWidth: 340
    minimumHeight: 640
    visible: true
    title: "DWGC 摇杆"
    color: "#080C12"

    // —— 主题（与封面同一套：深空底 + 薄荷绿 / 电波蓝） ——
    readonly property color accent: "#35E0A1"
    readonly property color accent2: "#4EA8FF"
    readonly property color cardBg: "#111823"
    readonly property color cardLine: "#1F2C3C"
    readonly property color lineSoft: "#182434"
    readonly property color textMain: "#E8F1FA"
    readonly property color textDim: "#7D8EA3"
    readonly property color textMute: "#526981"
    readonly property color warn: "#FFB454"
    readonly property color danger: "#FF7B72"
    readonly property string monoFont: Qt.platform.os === "android" ? "monospace" : "Consolas"
    readonly property string appVer: "0.1.10"
    // 双摇杆盘边长：窗口宽 - 卡片外边距 24 - 卡片内边距 28 - 中间间距 12
    readonly property int padSize: Math.floor((win.width - 64) / 2)
    // 四套档案（死区为固件 v0.9.45+ 出厂预设 kProfilePresets 的值，仅作说明，实际以设备回读为准）
    readonly property var profileModels: [
        { n: 1, name: "竞速", preset: "预设死区 60 mV" },
        { n: 2, name: "精准", preset: "预设死区 73 mV" },
        { n: 3, name: "格斗", preset: "预设死区 105 mV" },
        { n: 4, name: "自定义", preset: "预设死区 75 mV" }
    ]

    // v0.1.9：0 监控 / 1 调参 / 2 工具 / 3 日志
    property int tab: 0
    readonly property var tabTitles: ["监控", "调参", "工具", "日志"]
    // 工具页手风琴：0 全收起 / 1 校准引导 / 2 配置备份 / 3 固件升级（一次只展开一组）
    property int toolOpen: 0

    // 死区滑条相对设备当前值是否有未应用的改动（决定「应用」按钮是否可点）
    property bool dzPending: false
    // v0.1.7：校准引导步骤 0 未开始 / 1 准备回中 / 2 扫幅 / 3 待完成 / 4 完成
    property int calStep: 0
    property bool calBusy: false
    property bool otaConfirm: false
    // v0.1.8：本地 HTTP OTA 接口从固件 v0.9.50 才有；更低版本（如 v0.9.49）设备上没有 /api/ota
    readonly property bool otaVersionOk: link.fwVer >= 950

    function cancelCalGuide() {
        calStep = 0
        calBusy = false
        link.setRawPolling(false)
    }
    function modeName(m) {
        return m === 1 ? "仅 HID" : (m === 2 ? "仅 UDP" : "双模")
    }
    function profileName(n) {
        return n === 1 ? "竞速" : n === 2 ? "精准" : n === 3 ? "格斗" : n === 4 ? "自定义" : "未归档"
    }
    function fwText(v) {
        if (v <= 0) return "—"
        // 固件 FW_VER_NUM = 9*100 + 55 对应 FW_VERSION "v0.9.55"（v0.1.8 及之前少写了 "0."）
        return "v0." + Math.floor(v / 100) + "." + (v % 100 < 10 ? "0" : "") + (v % 100)
    }
    function hex2(v) {
        var s = Number(v).toString(16).toUpperCase()
        return s.length < 2 ? "0" + s : s
    }
    function toggleTool(n) {
        win.toolOpen = (win.toolOpen === n) ? 0 : n
    }

    // 进入应用即自动握手：开机到看到轴值不超过 5 s（任务书 M32 判据）。
    Component.onCompleted: {
        // 桌面调试/截图可加 --tab=0..3、--tool=0..3、--ip=地址 直接进入指定状态；Android 无参数，自动忽略
        var args = Qt.application.arguments
        for (var i = 0; i < args.length; ++i) {
            if (args[i].indexOf("--tab=") === 0) {
                var t = parseInt(args[i].substring(6))
                if (t >= 0 && t <= 3) win.tab = t
            } else if (args[i].indexOf("--tool=") === 0) {
                var k = parseInt(args[i].substring(7))
                if (k >= 0 && k <= 3) { win.tab = 2; win.toolOpen = k }
            } else if (args[i].indexOf("--ip=") === 0) {
                ipField.text = args[i].substring(5)
            }
        }
        link.start(ipField.text)
        link.refreshFirmwareFiles()
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // ================= 固定顶栏 =================
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 14
            Layout.rightMargin: 14
            Layout.topMargin: 12
            Layout.bottomMargin: 10
            spacing: 10

            Rectangle {
                Layout.preferredWidth: 38
                Layout.preferredHeight: 38
                radius: 11
                color: "#12352A"
                border.color: win.accent
                border.width: 1
                Text {
                    anchors.centerIn: parent
                    text: "D"
                    color: win.accent
                    font.pixelSize: 20
                    font.bold: true
                }
            }
            ColumnLayout {
                spacing: 0
                Layout.fillWidth: true
                Text {
                    text: "DWGC 摇杆"
                    color: win.textMain
                    font.pixelSize: 17
                    font.bold: true
                }
                Text {
                    Layout.fillWidth: true
                    text: "手机端 v" + win.appVer + " · Qt Quick / UDP 4210"
                    color: win.textDim
                    font.pixelSize: 10
                    elide: Text.ElideRight
                }
            }
            // 连接状态胶囊：红点呼吸表示等待设备；点击回到「监控」页
            Rectangle {
                Layout.preferredWidth: 88
                Layout.preferredHeight: 30
                radius: 15
                color: link.connected ? "#12352A" : "#2A1517"
                border.color: link.connected ? win.accent : "#5A2A2E"
                border.width: 1
                RowLayout {
                    anchors.centerIn: parent
                    spacing: 6
                    Rectangle {
                        Layout.preferredWidth: 8
                        Layout.preferredHeight: 8
                        radius: 4
                        color: link.connected ? win.accent : win.danger
                        SequentialAnimation on opacity {
                            running: !link.connected
                            loops: Animation.Infinite
                            NumberAnimation { to: 0.25; duration: 700 }
                            NumberAnimation { to: 1.0; duration: 700 }
                        }
                    }
                    Text {
                        text: link.connected ? "已连接" : "未连接"
                        color: link.connected ? win.accent : "#FF8F8F"
                        font.pixelSize: 11
                        font.bold: true
                    }
                }
                MouseArea {
                    anchors.fill: parent
                    onClicked: win.tab = 0
                }
            }
        }

        // ================= 页签内容 =================
        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: win.tab

            // ------------------------------------------------ 0 监控
            ScrollView {
                id: monScroll
                clip: true
                contentWidth: win.width
                ScrollBar.vertical.policy: ScrollBar.AsNeeded

                ColumnLayout {
                    width: win.width
                    spacing: 12
                    Item { Layout.preferredHeight: 2 }

                    // —— 连接 & RTT ——
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.leftMargin: 12
                        Layout.rightMargin: 12
                        implicitHeight: connCol.implicitHeight + 28
                        radius: 18
                        color: win.cardBg
                        border.color: win.cardLine

                        ColumnLayout {
                            id: connCol
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 10

                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 8
                                TextField {
                                    id: ipField
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 44
                                    text: "192.168.4.1"
                                    placeholderText: "设备 IP"
                                    color: win.textMain
                                    font.pixelSize: 15
                                    selectByMouse: true
                                    inputMethodHints: Qt.ImhPreferNumbers
                                    leftPadding: 12
                                    rightPadding: 12
                                    verticalAlignment: TextInput.AlignVCenter
                                    background: Rectangle {
                                        radius: 12
                                        color: "#0A1018"
                                        border.color: ipField.activeFocus ? win.accent : win.cardLine
                                        border.width: ipField.activeFocus ? 1.5 : 1
                                    }
                                }
                                Button {
                                    text: link.connected ? "断开" : "连接"
                                    Layout.preferredWidth: 84
                                    Layout.preferredHeight: 44
                                    onClicked: {
                                        if (link.connected) link.stop()
                                        else link.start(ipField.text)
                                    }
                                    background: Rectangle {
                                        radius: 12
                                        color: parent.down ? "#1E9E72" : (link.connected ? "#243244" : win.accent)
                                    }
                                    contentItem: Text {
                                        text: parent.text
                                        color: link.connected ? win.textMain : "#04140D"
                                        font.bold: true
                                        font.pixelSize: 15
                                        horizontalAlignment: Text.AlignHCenter
                                        verticalAlignment: Text.AlignVCenter
                                    }
                                }
                            }

                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 8
                                Text {
                                    Layout.fillWidth: true
                                    text: link.status
                                    color: link.connected ? win.accent : win.textDim
                                    font.pixelSize: 12
                                    elide: Text.ElideRight
                                }
                                Rectangle {
                                    visible: link.rttMs >= 0
                                    Layout.preferredHeight: 24
                                    Layout.preferredWidth: rttNow.implicitWidth + 16
                                    radius: 8
                                    color: "#0A1826"
                                    border.color: "#17324A"
                                    Text {
                                        id: rttNow
                                        anchors.centerIn: parent
                                        text: link.rttMs + " ms"
                                        color: win.accent2
                                        font.pixelSize: 12
                                        font.bold: true
                                        font.family: win.monoFont
                                    }
                                }
                            }

                            Rectangle {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 1
                                color: win.lineSoft
                            }

                            // RTT 统计（M32 验收：100 次样本 P95 ≤ 200 ms）
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 6
                                Text {
                                    Layout.fillWidth: true
                                    text: "RTT 统计 · ms"
                                    color: win.textDim
                                    font.pixelSize: 11
                                }
                                Button {
                                    text: "清零"
                                    Layout.preferredWidth: 58
                                    Layout.preferredHeight: 32
                                    onClicked: link.resetRttStats()
                                    background: Rectangle {
                                        radius: 8
                                        color: parent.down ? "#16202E" : "#0A1018"
                                        border.color: win.cardLine
                                    }
                                    contentItem: Text {
                                        text: parent.text
                                        color: win.textDim
                                        font.pixelSize: 11
                                        horizontalAlignment: Text.AlignHCenter
                                        verticalAlignment: Text.AlignVCenter
                                    }
                                }
                                Button {
                                    text: "导出"
                                    Layout.preferredWidth: 58
                                    Layout.preferredHeight: 32
                                    onClicked: link.exportRttCsv()
                                    background: Rectangle {
                                        radius: 8
                                        color: parent.down ? "#16202E" : "#0A1018"
                                        border.color: win.cardLine
                                    }
                                    contentItem: Text {
                                        text: parent.text
                                        color: win.accent2
                                        font.pixelSize: 11
                                        horizontalAlignment: Text.AlignHCenter
                                        verticalAlignment: Text.AlignVCenter
                                    }
                                }
                            }

                            // 五格统计：样本数 / 最小 / P50 / P95 / 最大
                            RowLayout {
                                Layout.fillWidth: true
                                visible: link.rttCount > 0
                                spacing: 0
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 0
                                    Text {
                                        Layout.alignment: Qt.AlignHCenter
                                        text: link.rttCount
                                        color: win.textMain
                                        font.pixelSize: 13
                                        font.bold: true
                                        font.family: win.monoFont
                                    }
                                    Text {
                                        Layout.alignment: Qt.AlignHCenter
                                        text: "样本 N"
                                        color: win.textMute
                                        font.pixelSize: 9
                                    }
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 0
                                    Text {
                                        Layout.alignment: Qt.AlignHCenter
                                        text: link.rttMin
                                        color: win.textMain
                                        font.pixelSize: 13
                                        font.bold: true
                                        font.family: win.monoFont
                                    }
                                    Text {
                                        Layout.alignment: Qt.AlignHCenter
                                        text: "MIN"
                                        color: win.textMute
                                        font.pixelSize: 9
                                    }
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 0
                                    Text {
                                        Layout.alignment: Qt.AlignHCenter
                                        text: link.rttP50
                                        color: win.textMain
                                        font.pixelSize: 13
                                        font.bold: true
                                        font.family: win.monoFont
                                    }
                                    Text {
                                        Layout.alignment: Qt.AlignHCenter
                                        text: "P50"
                                        color: win.textMute
                                        font.pixelSize: 9
                                    }
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 0
                                    Text {
                                        Layout.alignment: Qt.AlignHCenter
                                        text: link.rttP95
                                        color: link.rttP95 > 200 ? win.warn : win.textMain
                                        font.pixelSize: 13
                                        font.bold: true
                                        font.family: win.monoFont
                                    }
                                    Text {
                                        Layout.alignment: Qt.AlignHCenter
                                        text: "P95"
                                        color: link.rttP95 > 200 ? win.warn : win.textMute
                                        font.pixelSize: 9
                                    }
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 0
                                    Text {
                                        Layout.alignment: Qt.AlignHCenter
                                        text: link.rttMax
                                        color: win.textMain
                                        font.pixelSize: 13
                                        font.bold: true
                                        font.family: win.monoFont
                                    }
                                    Text {
                                        Layout.alignment: Qt.AlignHCenter
                                        text: "MAX"
                                        color: win.textMute
                                        font.pixelSize: 9
                                    }
                                }
                            }
                            Text {
                                Layout.fillWidth: true
                                visible: link.rttCount === 0
                                text: "暂无样本 · 连接后每次参数应答自动入表（验收目标 P95 ≤ 200 ms）"
                                color: win.textMute
                                font.pixelSize: 10
                                wrapMode: Text.Wrap
                            }
                        }
                    }

                    // —— 实时输入（主卡） ——
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.leftMargin: 12
                        Layout.rightMargin: 12
                        implicitHeight: inputCol.implicitHeight + 28
                        radius: 18
                        color: win.cardBg
                        border.color: win.cardLine

                        ColumnLayout {
                            id: inputCol
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 10

                            RowLayout {
                                Layout.fillWidth: true
                                Text {
                                    text: "实时输入"
                                    color: win.textMain
                                    font.pixelSize: 15
                                    font.bold: true
                                }
                                Item { Layout.fillWidth: true }
                                Rectangle {
                                    Layout.preferredHeight: 24
                                    Layout.preferredWidth: btnHex.implicitWidth + 16
                                    radius: 8
                                    color: "#0A1018"
                                    border.color: win.cardLine
                                    Text {
                                        id: btnHex
                                        anchors.centerIn: parent
                                        text: "按键 0x" + hex2(link.buttons)
                                        color: win.textDim
                                        font.family: win.monoFont
                                        font.pixelSize: 11
                                    }
                                }
                            }

                            RowLayout {
                                Layout.fillWidth: true
                                Layout.topMargin: 2
                                spacing: 12

                                // 左摇杆
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 6
                                    Item {
                                        id: padL
                                        Layout.preferredWidth: win.padSize
                                        Layout.preferredHeight: win.padSize
                                        Layout.alignment: Qt.AlignHCenter
                                        opacity: link.connected ? 1.0 : 0.55
                                        Rectangle {
                                            anchors.fill: parent
                                            radius: width / 2
                                            color: "#0A1018"
                                            border.color: "#25384C"
                                            border.width: 1
                                        }
                                        Rectangle {
                                            anchors.fill: parent
                                            anchors.margins: parent.width * 0.16
                                            radius: width / 2
                                            color: "transparent"
                                            border.color: "#1B2C40"
                                            border.width: 1
                                        }
                                        Rectangle {
                                            anchors.centerIn: parent
                                            width: parent.width * 0.62
                                            height: 1
                                            color: "#16273A"
                                        }
                                        Rectangle {
                                            anchors.centerIn: parent
                                            width: 1
                                            height: parent.height * 0.62
                                            color: "#16273A"
                                        }
                                        Rectangle {
                                            anchors.centerIn: parent
                                            width: 8; height: 8; radius: 4
                                            color: "transparent"
                                            border.color: "#28405A"
                                            border.width: 1
                                        }
                                        // 光晕 + 轴点
                                        Rectangle {
                                            width: 38; height: 38; radius: 19
                                            color: win.accent
                                            opacity: 0.16
                                            x: padL.width / 2 - width / 2 + (link.x / 2000.0) * (padL.width / 2 - 20)
                                            y: padL.height / 2 - height / 2 - (link.y / 2000.0) * (padL.height / 2 - 20)
                                        }
                                        Rectangle {
                                            width: 26; height: 26; radius: 13
                                            color: win.accent
                                            border.color: "#082018"
                                            border.width: 2
                                            x: padL.width / 2 - width / 2 + (link.x / 2000.0) * (padL.width / 2 - 20)
                                            y: padL.height / 2 - height / 2 - (link.y / 2000.0) * (padL.height / 2 - 20)
                                        }
                                        Text {
                                            anchors.horizontalCenter: parent.horizontalCenter
                                            anchors.bottom: parent.bottom
                                            anchors.bottomMargin: parent.height * 0.08
                                            text: "L"
                                            color: "#40536A"
                                            font.pixelSize: 12
                                            font.bold: true
                                        }
                                    }
                                    RowLayout {
                                        Layout.alignment: Qt.AlignHCenter
                                        spacing: 10
                                        Text {
                                            text: "X " + link.x
                                            color: win.textMain
                                            font.family: win.monoFont
                                            font.pixelSize: 12
                                        }
                                        Text {
                                            text: "Y " + link.y
                                            color: win.textMain
                                            font.family: win.monoFont
                                            font.pixelSize: 12
                                        }
                                    }
                                }

                                // 右摇杆
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 6
                                    Item {
                                        id: padR
                                        Layout.preferredWidth: win.padSize
                                        Layout.preferredHeight: win.padSize
                                        Layout.alignment: Qt.AlignHCenter
                                        opacity: link.connected ? 1.0 : 0.55
                                        Rectangle {
                                            anchors.fill: parent
                                            radius: width / 2
                                            color: "#0A1018"
                                            border.color: "#25384C"
                                            border.width: 1
                                        }
                                        Rectangle {
                                            anchors.fill: parent
                                            anchors.margins: parent.width * 0.16
                                            radius: width / 2
                                            color: "transparent"
                                            border.color: "#1B2C40"
                                            border.width: 1
                                        }
                                        Rectangle {
                                            anchors.centerIn: parent
                                            width: parent.width * 0.62
                                            height: 1
                                            color: "#16273A"
                                        }
                                        Rectangle {
                                            anchors.centerIn: parent
                                            width: 1
                                            height: parent.height * 0.62
                                            color: "#16273A"
                                        }
                                        Rectangle {
                                            anchors.centerIn: parent
                                            width: 8; height: 8; radius: 4
                                            color: "transparent"
                                            border.color: "#28405A"
                                            border.width: 1
                                        }
                                        Rectangle {
                                            width: 38; height: 38; radius: 19
                                            color: win.accent2
                                            opacity: 0.16
                                            x: padR.width / 2 - width / 2 + (link.x2 / 2000.0) * (padR.width / 2 - 20)
                                            y: padR.height / 2 - height / 2 - (link.y2 / 2000.0) * (padR.height / 2 - 20)
                                        }
                                        Rectangle {
                                            width: 26; height: 26; radius: 13
                                            color: win.accent2
                                            border.color: "#081828"
                                            border.width: 2
                                            x: padR.width / 2 - width / 2 + (link.x2 / 2000.0) * (padR.width / 2 - 20)
                                            y: padR.height / 2 - height / 2 - (link.y2 / 2000.0) * (padR.height / 2 - 20)
                                        }
                                        Text {
                                            anchors.horizontalCenter: parent.horizontalCenter
                                            anchors.bottom: parent.bottom
                                            anchors.bottomMargin: parent.height * 0.08
                                            text: "R"
                                            color: "#40536A"
                                            font.pixelSize: 12
                                            font.bold: true
                                        }
                                    }
                                    RowLayout {
                                        Layout.alignment: Qt.AlignHCenter
                                        spacing: 10
                                        Text {
                                            text: "X " + link.x2
                                            color: win.textMain
                                            font.family: win.monoFont
                                            font.pixelSize: 12
                                        }
                                        Text {
                                            text: "Y " + link.y2
                                            color: win.textMain
                                            font.family: win.monoFont
                                            font.pixelSize: 12
                                        }
                                    }
                                }
                            }

                            // 扳机（双向条：左负右正，满量程 ±1000）
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 2
                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 8
                                    Text {
                                        text: "扳机"
                                        color: win.textDim
                                        font.pixelSize: 12
                                        Layout.preferredWidth: 30
                                    }
                                    Item {
                                        id: trigBar
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 16
                                        Rectangle {
                                            anchors.verticalCenter: parent.verticalCenter
                                            width: parent.width
                                            height: 8
                                            radius: 4
                                            color: "#0A1018"
                                            border.color: win.lineSoft
                                            border.width: 1
                                        }
                                        Rectangle {
                                            anchors.verticalCenter: parent.verticalCenter
                                            height: 8
                                            radius: 4
                                            // 双向条以中线为零点，每侧只有整条的一半宽：满量程 ±1000 对应半宽。
                                            // v0.1.10 修复：原先按整条宽 * |trig| / 1000 算，|trig|>500 就冲出显示槽。
                                            readonly property real trigMag: Math.min(1000, Math.abs(link.trig))
                                            width: Math.max(4, (trigBar.width / 2) * trigMag / 1000.0)
                                            x: link.trig >= 0 ? trigBar.width / 2 : trigBar.width / 2 - width
                                            color: link.trig >= 0 ? win.accent : win.accent2
                                            opacity: link.connected ? 1.0 : 0.55
                                        }
                                        Rectangle {
                                            anchors.horizontalCenter: parent.horizontalCenter
                                            anchors.verticalCenter: parent.verticalCenter
                                            width: 2
                                            height: 14
                                            radius: 1
                                            color: "#526981"
                                        }
                                    }
                                    Text {
                                        text: link.trig
                                        color: win.textMain
                                        font.pixelSize: 13
                                        font.family: win.monoFont
                                        font.bold: true
                                        Layout.preferredWidth: 50
                                        horizontalAlignment: Text.AlignRight
                                    }
                                }
                                RowLayout {
                                    Layout.fillWidth: true
                                    Layout.leftMargin: 38
                                    Layout.rightMargin: 58
                                    Text {
                                        text: "-1000"
                                        color: win.textMute
                                        font.pixelSize: 9
                                        font.family: win.monoFont
                                    }
                                    Item { Layout.fillWidth: true }
                                    Text {
                                        text: "0"
                                        color: win.textMute
                                        font.pixelSize: 9
                                        font.family: win.monoFont
                                    }
                                    Item { Layout.fillWidth: true }
                                    Text {
                                        text: "+1000"
                                        color: win.textMute
                                        font.pixelSize: 9
                                        font.family: win.monoFont
                                    }
                                }
                            }
                        }
                    }

                    Item { Layout.preferredHeight: 8 }
                }
            }

            // ------------------------------------------------ 1 调参
            ScrollView {
                id: tuneScroll
                clip: true
                contentWidth: win.width
                ScrollBar.vertical.policy: ScrollBar.AsNeeded

                ColumnLayout {
                    width: win.width
                    spacing: 12
                    Item { Layout.preferredHeight: 2 }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.leftMargin: 12
                        Layout.rightMargin: 12
                        implicitHeight: paramCol.implicitHeight + 28
                        radius: 18
                        color: win.cardBg
                        border.color: win.cardLine

                        ColumnLayout {
                            id: paramCol
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 12

                            RowLayout {
                                Layout.fillWidth: true
                                Text {
                                    text: "设备参数"
                                    color: win.textMain
                                    font.pixelSize: 15
                                    font.bold: true
                                }
                                Item { Layout.fillWidth: true }
                                Text {
                                    text: fwText(link.fwVer) + " · " + (link.railMv > 0 ? (link.railMv / 1000).toFixed(2) + " V" : "—")
                                    color: win.textDim
                                    font.pixelSize: 11
                                    font.family: win.monoFont
                                }
                            }

                            // 摇杆死区（可调 29–145 mV = 正向跨度的 2%–10%，与固件 config.h DEADZONE_MIN_MV/MAX_MV 一致）
                            // 注意：Slider 不能用 `value: link.deadzone` 绑定——用户一拖，绑定就被打断，
                            // 之后切档案/设备回读都不会再更新（v0.1.1 的「死区显示不正常」根源）。
                            // 改成由 syncFromDevice() 在设备值变化时显式同步。
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 4
                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 8
                                    ColumnLayout {
                                        spacing: 0
                                        Text {
                                            text: "摇杆死区"
                                            color: win.textMain
                                            font.pixelSize: 13
                                        }
                                        Text {
                                            text: "29–145 mV（2%–10%）· 应用后写入 NVS"
                                            color: win.textMute
                                            font.pixelSize: 9
                                        }
                                    }
                                    Item { Layout.fillWidth: true }
                                    Text {
                                        id: dzLabel
                                        text: Math.round(dz.value) + " mV"
                                        color: win.dzPending ? win.accent2 : win.textMain
                                        font.pixelSize: 15
                                        font.bold: true
                                        font.family: win.monoFont
                                    }
                                    Button {
                                        text: "应用"
                                        enabled: win.dzPending && link.connected
                                        Layout.preferredWidth: 62
                                        Layout.preferredHeight: 36
                                        opacity: enabled ? 1.0 : 0.45
                                        onClicked: {
                                            win.dzPending = false
                                            link.setDeadzone(Math.round(dz.value))
                                        }
                                        background: Rectangle {
                                            radius: 10
                                            color: parent.down ? "#1E9E72" : "#1B4A3A"
                                            border.color: win.accent
                                            border.width: 1
                                        }
                                        contentItem: Text {
                                            text: parent.text
                                            color: win.accent
                                            font.pixelSize: 13
                                            font.bold: true
                                            horizontalAlignment: Text.AlignHCenter
                                            verticalAlignment: Text.AlignVCenter
                                        }
                                    }
                                }
                                Slider {
                                    id: dz
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 40
                                    from: 29; to: 145; stepSize: 1
                                    function syncFromDevice() {
                                        var d = link.deadzone > 0 ? link.deadzone : 75
                                        value = Math.max(29, Math.min(145, d))
                                    }
                                    Component.onCompleted: syncFromDevice()
                                    onMoved: dzPending = true
                                    onPressedChanged: if (!pressed) dzPending = Math.abs(Math.round(value) - link.deadzone) > 0
                                    background: Rectangle {
                                        x: dz.leftPadding
                                        y: dz.topPadding + dz.availableHeight / 2 - height / 2
                                        implicitWidth: 200
                                        implicitHeight: 6
                                        width: dz.availableWidth
                                        height: 6
                                        radius: 3
                                        color: "#0A1018"
                                        border.color: win.cardLine
                                        border.width: 1
                                        Rectangle {
                                            width: dz.visualPosition * parent.width
                                            height: parent.height
                                            radius: 3
                                            color: win.accent
                                            opacity: 0.75
                                        }
                                    }
                                    handle: Rectangle {
                                        x: dz.leftPadding + dz.visualPosition * (dz.availableWidth - width)
                                        y: dz.topPadding + dz.availableHeight / 2 - height / 2
                                        width: 26
                                        height: 26
                                        radius: 13
                                        color: dz.pressed ? win.accent : "#E8F1FA"
                                        border.color: win.accent
                                        border.width: 2
                                    }
                                }
                                Text {
                                    Layout.fillWidth: true
                                    visible: win.dzPending
                                    text: link.connected ? "有未应用的改动 — 点「应用」写入设备" : "有未应用的改动 — 未连接设备，连接后才能应用"
                                    color: win.accent2
                                    font.pixelSize: 10
                                }
                            }

                            Rectangle {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 1
                                color: win.lineSoft
                            }

                            // 输出模式：0 双模 / 1 仅 HID / 2 仅 UDP
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 6
                                RowLayout {
                                    Layout.fillWidth: true
                                    Text {
                                        text: "输出模式"
                                        color: win.textMain
                                        font.pixelSize: 13
                                    }
                                    Item { Layout.fillWidth: true }
                                    Text {
                                        text: win.modeName(link.mode)
                                        color: win.accent
                                        font.pixelSize: 11
                                        font.bold: true
                                    }
                                }
                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 8
                                    Repeater {
                                        model: ["双模", "HID", "UDP"]
                                        delegate: Button {
                                            required property string modelData
                                            required property int index
                                            Layout.fillWidth: true
                                            Layout.preferredHeight: 40
                                            text: modelData
                                            onClicked: link.setMode(index)
                                            background: Rectangle {
                                                radius: 10
                                                color: link.mode === index ? "#1B4A3A" : (parent.down ? "#131C29" : "#0A1018")
                                                border.color: link.mode === index ? win.accent : win.cardLine
                                            }
                                            contentItem: Text {
                                                text: parent.text
                                                color: link.mode === index ? win.accent : win.textDim
                                                font.pixelSize: 13
                                                font.bold: link.mode === index
                                                horizontalAlignment: Text.AlignHCenter
                                                verticalAlignment: Text.AlignVCenter
                                            }
                                        }
                                    }
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: "双模：HID + UDP 同时输出 · 仅 HID：只出 USB 手柄并停发 UDP 遥测 · 仅 UDP：只出 UDP 调试数据流"
                                    color: win.textMute
                                    font.pixelSize: 10
                                    wrapMode: Text.Wrap
                                    lineHeight: 1.15
                                }
                                Text {
                                    Layout.fillWidth: true
                                    visible: link.connected && link.mode === 1
                                    text: "当前为「仅 HID」：UDP 遥测已停发，App 稍后会判定未连接；要恢复监看请切回「双模」或「仅 UDP」。"
                                    color: win.warn
                                    font.pixelSize: 10
                                    wrapMode: Text.Wrap
                                }
                            }

                            Rectangle {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 1
                                color: win.lineSoft
                            }

                            // 四套档案（2×2 卡片）
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 8
                                RowLayout {
                                    Layout.fillWidth: true
                                    Text {
                                        text: "四套档案"
                                        color: win.textMain
                                        font.pixelSize: 13
                                    }
                                    Item { Layout.fillWidth: true }
                                    Text {
                                        text: "当前：" + profileName(link.profile)
                                        color: win.accent2
                                        font.pixelSize: 11
                                        font.bold: true
                                    }
                                }
                                GridLayout {
                                    Layout.fillWidth: true
                                    columns: 2
                                    columnSpacing: 8
                                    rowSpacing: 8
                                    Repeater {
                                        model: win.profileModels
                                        delegate: Button {
                                            required property var modelData
                                            Layout.fillWidth: true
                                            Layout.preferredHeight: 58
                                            leftPadding: 10
                                            rightPadding: 10
                                            topPadding: 0
                                            bottomPadding: 0
                                            onClicked: {
                                                // 切档案时丢弃未应用的滑条拖动，等新档案参数回读后再同步。
                                                win.dzPending = false
                                                dz.syncFromDevice()
                                                link.setProfile(modelData.n)
                                            }
                                            background: Rectangle {
                                                radius: 12
                                                color: link.profile === modelData.n ? "#16344F" : (parent.down ? "#131C29" : "#0A1018")
                                                border.color: link.profile === modelData.n ? win.accent2 : win.cardLine
                                            }
                                            contentItem: RowLayout {
                                                spacing: 10
                                                Rectangle {
                                                    Layout.preferredWidth: 30
                                                    Layout.preferredHeight: 30
                                                    radius: 9
                                                    color: link.profile === modelData.n ? "#1E4A6E" : "#101A26"
                                                    border.color: link.profile === modelData.n ? win.accent2 : win.cardLine
                                                    Text {
                                                        anchors.centerIn: parent
                                                        text: modelData.n
                                                        color: link.profile === modelData.n ? win.accent2 : win.textDim
                                                        font.pixelSize: 13
                                                        font.bold: true
                                                        font.family: win.monoFont
                                                    }
                                                }
                                                ColumnLayout {
                                                    spacing: 1
                                                    Layout.fillWidth: true
                                                    Text {
                                                        text: modelData.name
                                                        color: link.profile === modelData.n ? win.textMain : "#C3D2E2"
                                                        font.pixelSize: 13
                                                        font.bold: true
                                                    }
                                                    Text {
                                                        text: modelData.preset
                                                        color: win.textMute
                                                        font.pixelSize: 9
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: "死区为固件出厂预设（竞速 60 / 精准 73 / 格斗 105 / 自定义 75 mV），切换后以滑条回读值为准。"
                                    color: win.textMute
                                    font.pixelSize: 9
                                    wrapMode: Text.Wrap
                                    lineHeight: 1.15
                                }
                            }
                        }
                    }

                    Item { Layout.preferredHeight: 8 }
                }
            }

            // ------------------------------------------------ 2 工具
            ScrollView {
                id: toolsScroll
                clip: true
                contentWidth: win.width
                ScrollBar.vertical.policy: ScrollBar.AsNeeded

                ColumnLayout {
                    width: win.width
                    spacing: 10
                    Item { Layout.preferredHeight: 2 }

                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.leftMargin: 16
                        Layout.rightMargin: 16
                        spacing: 0
                        Text {
                            text: "设备工具"
                            color: win.textMain
                            font.pixelSize: 15
                            font.bold: true
                        }
                        Text {
                            text: "校准引导 · 配置备份 / 恢复 · 固件升级（点标题展开）"
                            color: win.textMute
                            font.pixelSize: 10
                        }
                    }

                    // ---- 工具 1：校准引导 ----
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.leftMargin: 12
                        Layout.rightMargin: 12
                        spacing: 8
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 60
                            radius: 16
                            color: win.toolOpen === 1 ? "#132234" : win.cardBg
                            border.color: win.toolOpen === 1 ? win.accent2 : win.cardLine
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 14
                                anchors.rightMargin: 14
                                spacing: 10
                                Rectangle {
                                    Layout.preferredWidth: 30
                                    Layout.preferredHeight: 30
                                    radius: 9
                                    color: "#16344F"
                                    border.color: win.accent2
                                    Text {
                                        anchors.centerIn: parent
                                        text: "1"
                                        color: win.accent2
                                        font.pixelSize: 13
                                        font.bold: true
                                        font.family: win.monoFont
                                    }
                                }
                                ColumnLayout {
                                    spacing: 1
                                    Layout.fillWidth: true
                                    Text {
                                        text: "校准引导"
                                        color: win.textMain
                                        font.pixelSize: 14
                                        font.bold: true
                                    }
                                    Text {
                                        Layout.fillWidth: true
                                        text: win.calStep === 0 ? "三步向导：回中 → 扫幅 → 一键校准"
                                              : (win.calStep === 4 ? "已完成 · 零点与极值已写入 NVS"
                                                                   : "进行中 · 步骤 " + win.calStep + "/3")
                                        color: win.calStep === 4 ? win.accent : win.textDim
                                        font.pixelSize: 10
                                        elide: Text.ElideRight
                                    }
                                }
                                Rectangle {
                                    Layout.preferredWidth: 46
                                    Layout.preferredHeight: 24
                                    radius: 12
                                    color: win.toolOpen === 1 ? "#16344F" : "#0A1018"
                                    border.color: win.toolOpen === 1 ? win.accent2 : win.cardLine
                                    Text {
                                        anchors.centerIn: parent
                                        text: win.toolOpen === 1 ? "收起" : "展开"
                                        color: win.toolOpen === 1 ? win.accent2 : win.textDim
                                        font.pixelSize: 10
                                    }
                                }
                            }
                            MouseArea {
                                anchors.fill: parent
                                onClicked: win.toggleTool(1)
                            }
                        }

                        // 校准引导正文
                        Rectangle {
                            visible: win.toolOpen === 1
                            Layout.fillWidth: true
                            implicitHeight: calCol.implicitHeight + 28
                            radius: 16
                            color: win.cardBg
                            border.color: win.cardLine
                            ColumnLayout {
                                id: calCol
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.top: parent.top
                                anchors.margins: 14
                                spacing: 10
                                Text {
                                    Layout.fillWidth: true
                                    color: win.textDim
                                    font.pixelSize: 11
                                    wrapMode: Text.Wrap
                                    text: win.calStep === 0
                                          ? "引导会通过 UDP 让设备清空本次极值，实时显示五路原始 mV，最后在回中状态触发一键校准（等价于串口按 c）；也可只重取中位（等价于 z）。"
                                          : win.calStep === 1
                                            ? "① 松开左右摇杆和扳机，让它们自然回中。确认下面五路 mV 在 200–2950 之间且读数稳定，再点「清空极值，开始扫幅」。"
                                            : win.calStep === 2
                                              ? "② 把左、右摇杆沿外圈推到底各转 2–3 圈；扳机向前、向后各推到底 2 次。看到 L/R 轴值接近 ±1000、扳机接近 ±1000 即可继续。"
                                              : win.calStep === 3
                                                ? "③ 松开所有轴让它们回到中位（原始值应接近步骤①），然后点「完成一键校准」。校准会保存零点与实测极值，断电不丢。"
                                                : "校准完成：新零点与实测极值已写入设备 NVS；如果改过当前档案，切换其他档案再切回来也会保留。"
                                }
                                Rectangle {
                                    Layout.fillWidth: true
                                    implicitHeight: rawInfo.implicitHeight + 16
                                    radius: 10
                                    color: "#0A1018"
                                    border.color: win.cardLine
                                    Text {
                                        id: rawInfo
                                        anchors.left: parent.left
                                        anchors.right: parent.right
                                        anchors.verticalCenter: parent.verticalCenter
                                        anchors.leftMargin: 10
                                        anchors.rightMargin: 10
                                        color: "#8FB3C9"
                                        font.family: win.monoFont
                                        font.pixelSize: 10
                                        lineHeight: 1.3
                                        wrapMode: Text.Wrap
                                        text: "raw mV  LX " + link.rawLx + "  LY " + link.rawLy + "  RX " + link.rawRx + "  RY " + link.rawRy + "  T " + link.rawTrig
                                              + "\n轴值    L(" + link.x + "," + link.y + ")  R(" + link.x2 + "," + link.y2 + ")  T " + link.trig
                                    }
                                }
                                RowLayout {
                                    spacing: 8
                                    Button {
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 40
                                        visible: win.calStep === 0
                                        text: "开始校准引导"
                                        enabled: link.connected && !link.otaBusy && !link.configBusy
                                        onClicked: {
                                            win.calStep = 1
                                            win.calBusy = false
                                            link.setRawPolling(true)
                                        }
                                        background: Rectangle { radius: 10; color: parent.enabled ? "#16344F" : "#101822"; border.color: parent.enabled ? win.accent2 : win.cardLine }
                                        contentItem: Text { text: parent.text; color: parent.enabled ? win.accent2 : win.textDim; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                    }
                                    Button {
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 40
                                        visible: win.calStep === 1
                                        text: "清空极值，开始扫幅"
                                        enabled: link.connected
                                        onClicked: {
                                            link.resetExtremes()
                                            win.calStep = 2
                                        }
                                        background: Rectangle { radius: 10; color: parent.enabled ? "#16344F" : "#101822"; border.color: parent.enabled ? win.accent2 : win.cardLine }
                                        contentItem: Text { text: parent.text; color: parent.enabled ? win.accent2 : win.textDim; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                    }
                                    Button {
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 40
                                        visible: win.calStep === 2
                                        text: "扫幅完成，准备回中"
                                        onClicked: win.calStep = 3
                                        background: Rectangle { radius: 10; color: "#16344F"; border.color: win.accent2 }
                                        contentItem: Text { text: parent.text; color: win.accent2; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                    }
                                    Button {
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 40
                                        visible: win.calStep === 3
                                        text: win.calBusy ? "校准中…" : "完成一键校准"
                                        enabled: link.connected && !win.calBusy
                                        onClicked: {
                                            win.calBusy = true
                                            link.applyCalibration()
                                        }
                                        background: Rectangle { radius: 10; color: parent.enabled ? "#16344F" : "#101822"; border.color: parent.enabled ? win.accent2 : win.cardLine }
                                        contentItem: Text { text: parent.text; color: parent.enabled ? win.accent2 : win.textDim; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                    }
                                    Button {
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 40
                                        visible: win.calStep === 3
                                        text: win.calBusy ? "处理中…" : "仅重取中位"
                                        enabled: link.connected && !win.calBusy
                                        onClicked: {
                                            win.calBusy = true
                                            link.zeroCalibration()
                                        }
                                        background: Rectangle { radius: 10; color: "#0A1018"; border.color: win.cardLine }
                                        contentItem: Text { text: parent.text; color: parent.enabled ? win.textMain : win.textDim; font.pixelSize: 12; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                    }
                                    Button {
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 40
                                        visible: win.calStep === 4
                                        text: "完成，退出引导"
                                        onClicked: win.cancelCalGuide()
                                        background: Rectangle { radius: 10; color: "#14352B"; border.color: win.accent }
                                        contentItem: Text { text: parent.text; color: win.accent; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                    }
                                    Button {
                                        Layout.preferredWidth: 64
                                        Layout.preferredHeight: 40
                                        visible: win.calStep >= 1 && win.calStep <= 3
                                        text: "取消"
                                        onClicked: win.cancelCalGuide()
                                        background: Rectangle { radius: 10; color: "#0A1018"; border.color: win.cardLine }
                                        contentItem: Text { text: parent.text; color: win.textDim; font.pixelSize: 12; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                    }
                                }
                            }
                        }
                    }

                    // ---- 工具 2：配置备份 / 恢复 ----
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.leftMargin: 12
                        Layout.rightMargin: 12
                        spacing: 8
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 60
                            radius: 16
                            color: win.toolOpen === 2 ? "#132234" : win.cardBg
                            border.color: win.toolOpen === 2 ? win.accent2 : win.cardLine
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 14
                                anchors.rightMargin: 14
                                spacing: 10
                                Rectangle {
                                    Layout.preferredWidth: 30
                                    Layout.preferredHeight: 30
                                    radius: 9
                                    color: "#16344F"
                                    border.color: win.accent2
                                    Text {
                                        anchors.centerIn: parent
                                        text: "2"
                                        color: win.accent2
                                        font.pixelSize: 13
                                        font.bold: true
                                        font.family: win.monoFont
                                    }
                                }
                                ColumnLayout {
                                    spacing: 1
                                    Layout.fillWidth: true
                                    Text {
                                        text: "配置备份 / 恢复"
                                        color: win.textMain
                                        font.pixelSize: 14
                                        font.bold: true
                                    }
                                    Text {
                                        Layout.fillWidth: true
                                        text: link.configStatus
                                        color: link.configStatus.indexOf("失败") >= 0 ? win.danger : win.textDim
                                        font.pixelSize: 10
                                        elide: Text.ElideRight
                                    }
                                }
                                Rectangle {
                                    Layout.preferredWidth: 46
                                    Layout.preferredHeight: 24
                                    radius: 12
                                    color: win.toolOpen === 2 ? "#16344F" : "#0A1018"
                                    border.color: win.toolOpen === 2 ? win.accent2 : win.cardLine
                                    Text {
                                        anchors.centerIn: parent
                                        text: win.toolOpen === 2 ? "收起" : "展开"
                                        color: win.toolOpen === 2 ? win.accent2 : win.textDim
                                        font.pixelSize: 10
                                    }
                                }
                            }
                            MouseArea {
                                anchors.fill: parent
                                onClicked: win.toggleTool(2)
                            }
                        }

                        // 备份 / 恢复正文
                        Rectangle {
                            visible: win.toolOpen === 2
                            Layout.fillWidth: true
                            implicitHeight: cfgCol.implicitHeight + 28
                            radius: 16
                            color: win.cardBg
                            border.color: win.cardLine
                            ColumnLayout {
                                id: cfgCol
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.top: parent.top
                                anchors.margins: 14
                                spacing: 10
                                RowLayout {
                                    Layout.fillWidth: true
                                    Text {
                                        Layout.fillWidth: true
                                        text: "把四套档案（含零点/量程标定、死区、曲线、模式）整体备份为一个本地 JSON；恢复时写回四套并自动切回备份时的档案号。"
                                        color: win.textDim
                                        font.pixelSize: 11
                                        wrapMode: Text.Wrap
                                    }
                                    Text {
                                        text: "本地 JSON"
                                        color: win.accent2
                                        font.pixelSize: 10
                                    }
                                }
                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 8
                                    Button {
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 42
                                        text: link.configBusy ? "处理中…" : "备份到 JSON"
                                        enabled: link.connected && !link.configBusy && !link.otaBusy
                                        onClicked: link.backupConfig()
                                        background: Rectangle {
                                            radius: 10
                                            color: parent.enabled ? (parent.down ? "#1B4570" : "#16344F") : "#101822"
                                            border.color: parent.enabled ? win.accent2 : win.cardLine
                                        }
                                        contentItem: Text {
                                            text: parent.text
                                            color: parent.enabled ? win.accent2 : win.textDim
                                            font.pixelSize: 12
                                            font.bold: true
                                            horizontalAlignment: Text.AlignHCenter
                                            verticalAlignment: Text.AlignVCenter
                                        }
                                    }
                                    Button {
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 42
                                        text: "从 JSON 恢复"
                                        enabled: link.connected && !link.configBusy && !link.otaBusy
                                        onClicked: link.restoreConfig()
                                        background: Rectangle {
                                            radius: 10
                                            color: parent.enabled ? (parent.down ? "#131C29" : "#0A1018") : "#101822"
                                            border.color: win.cardLine
                                        }
                                        contentItem: Text {
                                            text: parent.text
                                            color: parent.enabled ? win.textMain : win.textDim
                                            font.pixelSize: 12
                                            horizontalAlignment: Text.AlignHCenter
                                            verticalAlignment: Text.AlignVCenter
                                        }
                                    }
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: link.configStatus
                                    color: link.configStatus.indexOf("失败") >= 0 ? win.danger : win.textDim
                                    font.pixelSize: 11
                                    wrapMode: Text.Wrap
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: "文件位置：Android/media/com.dwgc.mobile/dwgc_backup.json"
                                    color: win.textMute
                                    font.pixelSize: 9
                                    wrapMode: Text.Wrap
                                }
                            }
                        }
                    }

                    // ---- 工具 3：固件升级 ----
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.leftMargin: 12
                        Layout.rightMargin: 12
                        spacing: 8
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 60
                            radius: 16
                            color: win.toolOpen === 3 ? "#132234" : win.cardBg
                            border.color: win.toolOpen === 3 ? win.accent2 : win.cardLine
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 14
                                anchors.rightMargin: 14
                                spacing: 10
                                Rectangle {
                                    Layout.preferredWidth: 30
                                    Layout.preferredHeight: 30
                                    radius: 9
                                    color: "#16344F"
                                    border.color: win.accent2
                                    Text {
                                        anchors.centerIn: parent
                                        text: "3"
                                        color: win.accent2
                                        font.pixelSize: 13
                                        font.bold: true
                                        font.family: win.monoFont
                                    }
                                }
                                ColumnLayout {
                                    spacing: 1
                                    Layout.fillWidth: true
                                    Text {
                                        text: "固件升级"
                                        color: win.textMain
                                        font.pixelSize: 14
                                        font.bold: true
                                    }
                                    Text {
                                        Layout.fillWidth: true
                                        text: link.otaBusy ? ("上传中 " + Math.round(link.otaProgress * 100) + "% · 当前 " + win.fwText(link.fwVer))
                                            : ("本地 HTTP OTA · 当前 " + win.fwText(link.fwVer))
                                        color: win.textDim
                                        font.pixelSize: 10
                                        elide: Text.ElideRight
                                    }
                                }
                                Rectangle {
                                    Layout.preferredWidth: 46
                                    Layout.preferredHeight: 24
                                    radius: 12
                                    color: win.toolOpen === 3 ? "#16344F" : "#0A1018"
                                    border.color: win.toolOpen === 3 ? win.accent2 : win.cardLine
                                    Text {
                                        anchors.centerIn: parent
                                        text: win.toolOpen === 3 ? "收起" : "展开"
                                        color: win.toolOpen === 3 ? win.accent2 : win.textDim
                                        font.pixelSize: 10
                                    }
                                }
                            }
                            MouseArea {
                                anchors.fill: parent
                                onClicked: win.toggleTool(3)
                            }
                        }

                        // 固件升级正文
                        Rectangle {
                            visible: win.toolOpen === 3
                            Layout.fillWidth: true
                            implicitHeight: otaCol.implicitHeight + 28
                            radius: 16
                            color: win.cardBg
                            border.color: win.cardLine
                            ColumnLayout {
                                id: otaCol
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.top: parent.top
                                anchors.margins: 14
                                spacing: 10
                                Text {
                                    Layout.fillWidth: true
                                    text: "纯 AP 本地 HTTP OTA：手机连 DWGC-AP 后把 .bin 上传到设备（POST /api/ota），设备边写分区边校验字节数与 CRC32，校验失败不切换分区。固件需为纯 AP 版 v0.9.50 及以上；如果板子已经降到 v0.9.49，它没有 /api/ota 服务，只能用 USB 重新烧回 v0.9.50+，不能靠 App 升回来。"
                                    color: win.textDim
                                    font.pixelSize: 11
                                    wrapMode: Text.Wrap
                                }
                                Text {
                                    Layout.fillWidth: true
                                    visible: link.connected && link.fwVer > 0 && link.fwVer < 950
                                    text: "当前固件 " + win.fwText(link.fwVer) + " 不支持本地 HTTP OTA（v0.9.50 起才有）。请先用 USB 烧录 v0.9.50 或更高版本，再回到 App 里升级。"
                                    color: win.warn
                                    font.pixelSize: 11
                                    wrapMode: Text.Wrap
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: "把固件 .bin 放到手机目录：" + link.firmwareDir
                                    color: win.textMute
                                    font.pixelSize: 9
                                    wrapMode: Text.Wrap
                                }
                                ComboBox {
                                    id: fwCombo
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 42
                                    model: link.firmwareFiles
                                    enabled: !link.otaBusy
                                    onCountChanged: {
                                        if (count > 0 && currentIndex < 0)
                                            currentIndex = 0
                                        win.otaConfirm = false
                                    }
                                    contentItem: Text {
                                        text: fwCombo.count > 0 ? fwCombo.currentText : "未找到 .bin（放入目录后点刷新）"
                                        color: fwCombo.count > 0 ? win.textMain : win.textDim
                                        font.pixelSize: 11
                                        elide: Text.ElideRight
                                        verticalAlignment: Text.AlignVCenter
                                        leftPadding: 12
                                    }
                                    background: Rectangle {
                                        radius: 10
                                        color: "#0A1018"
                                        border.color: win.cardLine
                                    }
                                }
                                RowLayout {
                                    spacing: 8
                                    Button {
                                        Layout.preferredWidth: 92
                                        Layout.preferredHeight: 42
                                        text: "刷新列表"
                                        enabled: !link.otaBusy
                                        onClicked: {
                                            link.refreshFirmwareFiles()
                                            win.otaConfirm = false
                                        }
                                        background: Rectangle { radius: 10; color: parent.down ? "#131C29" : "#0A1018"; border.color: win.cardLine }
                                        contentItem: Text { text: parent.text; color: parent.enabled ? win.textMain : win.textDim; font.pixelSize: 12; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                    }
                                    Button {
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 42
                                        text: link.otaBusy ? "正在升级…" : (win.otaConfirm ? "确认升级？再点一次" : "开始升级")
                                        enabled: link.connected && win.otaVersionOk && !link.otaBusy && fwCombo.count > 0
                                        onClicked: {
                                            if (!win.otaConfirm) {
                                                win.otaConfirm = true
                                            } else {
                                                win.otaConfirm = false
                                                link.startFirmwareUpgrade(fwCombo.currentText)
                                            }
                                        }
                                        background: Rectangle {
                                            radius: 10
                                            color: parent.enabled ? (win.otaConfirm ? "#4A2A12" : "#16344F") : "#101822"
                                            border.color: parent.enabled ? (win.otaConfirm ? win.warn : win.accent2) : win.cardLine
                                        }
                                        contentItem: Text {
                                            text: parent.text
                                            color: parent.enabled ? (win.otaConfirm ? win.warn : win.accent2) : win.textDim
                                            font.pixelSize: 12
                                            font.bold: true
                                            horizontalAlignment: Text.AlignHCenter
                                            verticalAlignment: Text.AlignVCenter
                                        }
                                    }
                                }
                                ProgressBar {
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 8
                                    visible: link.otaBusy || link.otaProgress > 0
                                    from: 0
                                    to: 1
                                    value: link.otaProgress
                                    background: Rectangle { radius: 4; color: "#0A1018"; border.color: win.cardLine }
                                    contentItem: Item {
                                        Rectangle {
                                            width: parent.width * Math.max(0, Math.min(1, link.otaProgress))
                                            height: parent.height
                                            radius: 4
                                            color: win.accent2
                                        }
                                    }
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: link.otaStatus
                                    color: link.otaStatus.indexOf("失败") >= 0 ? win.danger : win.textDim
                                    font.pixelSize: 11
                                    wrapMode: Text.Wrap
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: "升级成功后设备会自动重启，App 会短暂变红再自动重连；重连后看顶部固件版本是否更新。升级期间不要断电。"
                                    color: win.textMute
                                    font.pixelSize: 9
                                    wrapMode: Text.Wrap
                                }
                            }
                        }
                    }

                    Item { Layout.preferredHeight: 8 }
                }
            }

            // ------------------------------------------------ 3 日志
            Item {
                ColumnLayout {
                    anchors.fill: parent
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.leftMargin: 16
                        Layout.rightMargin: 16
                        Layout.topMargin: 4
                        spacing: 10
                        ColumnLayout {
                            spacing: 0
                            Layout.fillWidth: true
                            Text {
                                text: "链路日志"
                                color: win.textMain
                                font.pixelSize: 15
                                font.bold: true
                            }
                            Text {
                                Layout.fillWidth: true
                                text: "握手、超时、参数被拒等事件 · 保留最近 80 行"
                                color: win.textMute
                                font.pixelSize: 10
                                elide: Text.ElideRight
                            }
                        }
                        Button {
                            text: "刷新参数"
                            Layout.preferredWidth: 92
                            Layout.preferredHeight: 36
                            onClicked: link.refresh()
                            background: Rectangle {
                                radius: 10
                                color: parent.down ? "#1B4A6A" : "#16344F"
                                border.color: win.accent2
                            }
                            contentItem: Text {
                                text: parent.text
                                color: win.accent2
                                font.pixelSize: 12
                                font.bold: true
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.leftMargin: 12
                        Layout.rightMargin: 12
                        Layout.bottomMargin: 12
                        radius: 18
                        color: win.cardBg
                        border.color: win.cardLine

                        Flickable {
                            id: logFlick
                            anchors.fill: parent
                            anchors.margins: 14
                            clip: true
                            contentWidth: width
                            contentHeight: logText.implicitHeight
                            boundsBehavior: Flickable.StopAtBounds
                            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                            onContentHeightChanged: contentY = Math.max(0, contentHeight - height)
                            Text {
                                id: logText
                                width: logFlick.width - 6
                                text: link.logText
                                color: "#8FB3C9"
                                font.family: win.monoFont
                                font.pixelSize: 11
                                lineHeight: 1.25
                                wrapMode: Text.Wrap
                            }
                        }
                    }
                }
            }
        }

        // ================= 底部四页签 =================
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 68
            color: "#0B1119"
            Rectangle {
                anchors.top: parent.top
                anchors.left: parent.left
                anchors.right: parent.right
                height: 1
                color: win.lineSoft
            }
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 10
                anchors.rightMargin: 10
                anchors.topMargin: 8
                anchors.bottomMargin: 10
                spacing: 6
                Repeater {
                    model: win.tabTitles
                    delegate: Rectangle {
                        id: tabItem
                        required property string modelData
                        required property int index
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: 12
                        color: win.tab === index ? "#15304A" : (tabMa.pressed ? "#101A26" : "transparent")
                        border.color: win.tab === index ? win.accent2 : "transparent"
                        border.width: 1
                        RowLayout {
                            anchors.centerIn: parent
                            spacing: 6
                            Rectangle {
                                Layout.preferredWidth: 6
                                Layout.preferredHeight: 6
                                radius: 3
                                color: win.accent2
                                opacity: win.tab === tabItem.index ? 1 : 0
                            }
                            Text {
                                text: tabItem.modelData
                                color: win.tab === tabItem.index ? win.accent2 : win.textDim
                                font.pixelSize: 13
                                font.bold: win.tab === tabItem.index
                            }
                        }
                        MouseArea {
                            id: tabMa
                            anchors.fill: parent
                            onClicked: win.tab = tabItem.index
                        }
                    }
                }
            }
        }
    }

    // ================= link 信号 =================
    Connections {
        target: link
        function onParamsChanged() {
            // v0.1.4：周期回读不能覆盖用户正在拖或尚未应用的死区改动，
            // 否则每 5 s 刷新会把滑条拉回设备旧值。
            if (!dz.pressed && !win.dzPending)
                dz.syncFromDevice()
        }
        function onCalibrationFinished(cmd, result) {
            if (cmd === 1)
                return
            win.calBusy = false
            if (cmd === 2 || cmd === 3) {
                if (result === 0) {
                    win.calStep = 4
                    link.setRawPolling(false)
                    link.refresh()
                }
            }
        }
    }
}