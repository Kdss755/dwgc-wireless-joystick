$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
. 'D:\DWGC\_t\figcheck\gdi_lib.ps1'

function Make-Fig22 {
    $fig = New-Fig 15.3 9.55; $g = $fig.g

    # ---------- left layer labels ----------
    Draw-Box $g 0.12 0.20 1.88 1.25
    Draw-Stack $g 0.12 0.20 1.88 1.25 @(@{ t = '云平台'; s = 10.3; b = $false }, @{ t = '配置层'; s = 10.3; b = $false }) 0.04
    Draw-Box $g 0.12 2.05 1.88 1.25
    Draw-Stack $g 0.12 2.05 1.88 1.25 @(@{ t = '应用层'; s = 10.2; b = $false }, @{ t = '上位机与移动端'; s = 6.6; b = $false }) 0.04
    Draw-Box $g 0.12 4.10 1.88 1.25
    Draw-Stack $g 0.12 4.10 1.88 1.25 @(@{ t = '无线链路层'; s = 9.2; b = $false }) 0.04
    Draw-Box $g 0.12 6.15 1.88 1.65
    Draw-Stack $g 0.12 6.15 1.88 1.65 @(@{ t = '终端层'; s = 10.3; b = $false }, @{ t = 'ESP32-S3'; s = 8.4; b = $false }) 0.05

    # ---------- Row A ----------
    Draw-Box $g 3.30 0.20 4.90 1.25
    Draw-Stack $g 3.30 0.20 4.90 1.25 @(@{ t = 'OneNET 物模型'; s = 10.3; b = $false }, @{ t = '档案整包 184 hex'; s = 8.9; b = $false }) 0.06
    Draw-Box $g 9.40 0.20 4.85 1.25
    Draw-Stack $g 9.40 0.20 4.85 1.25 @(@{ t = '档案下发与恢复'; s = 10.3; b = $false }, @{ t = 'MQTT 属性 · 整包校验'; s = 8.6; b = $false }) 0.06
    Draw-Poly $g @(@(8.20, 0.82), @(9.40, 0.82)) $false $true $true

    # ---------- Row B ----------
    Draw-Box $g 3.30 2.05 3.30 1.25
    Draw-Stack $g 3.30 2.05 3.30 1.25 @(@{ t = '上位机 Qt 6'; s = 10.2; b = $false }, @{ t = '坐标·曲线·参数'; s = 8.5; b = $false }) 0.06
    Draw-Box $g 8.40 2.05 5.50 1.25
    Draw-Stack $g 8.40 2.05 5.50 1.25 @(@{ t = '移动端 Qt for Android'; s = 10.2; b = $false }, @{ t = '引导 · 下发 · 备份'; s = 8.6; b = $false }) 0.06

    # ---------- Row C ----------
    Draw-Box $g 3.30 4.10 4.70 1.25
    Draw-Stack $g 3.30 4.10 4.70 1.25 @(@{ t = '2.4 GHz Wi-Fi / UDP'; s = 9.9; b = $false }, @{ t = '100 帧/s，心跳 10 帧/s'; s = 8.6; b = $false }) 0.06
    Draw-Box $g 9.40 4.10 4.85 1.25
    Draw-Stack $g 9.40 4.10 4.85 1.25 @(@{ t = '断线判定 + 轴值回中'; s = 9.9; b = $false }, @{ t = '200 ms 判定 · 1 帧回中'; s = 8.6; b = $false }) 0.06

    # ---------- Row D ----------
    Draw-Box $g 3.30 6.15 3.00 1.65
    Draw-Stack $g 3.30 6.15 3.00 1.65 @(@{ t = 'ADC1 四轴与扳机'; s = 9.3; b = $false }, @{ t = '200 Hz（5 ms）'; s = 8.0; b = $false }, @{ t = 'I2C 六轴体感 100 Hz'; s = 8.0; b = $false }) 0.05
    Draw-Box $g 6.65 6.15 2.70 1.65
    Draw-Stack $g 6.65 6.15 2.70 1.65 @(@{ t = '三键 + OLED'; s = 9.3; b = $false }, @{ t = '状态与引导'; s = 8.4; b = $false }) 0.06
    Draw-Box $g 9.70 6.15 1.95 1.65
    Draw-Stack $g 9.70 6.15 1.95 1.65 @(@{ t = 'USB HID'; s = 9.4; b = $false }, @{ t = '免驱 · 1 ms'; s = 8.0; b = $false }) 0.06
    Draw-Box $g 12.00 6.15 2.25 1.65
    Draw-Stack $g 12.00 6.15 2.25 1.65 @(@{ t = 'NVS / 备用分区'; s = 8.2; b = $false }, @{ t = '四套配置·OTA'; s = 8.0; b = $false }) 0.06

    # ---------- arrows ----------
    # 上位机 <-> 2.4G
    Draw-Poly $g @(@(4.95, 3.30), @(4.95, 4.10)) $false $true $true
    Draw-LineText $g 'UDP 100 帧/s' 7.0 5.08 3.36 1.80 0.34 'left'
    Draw-LineText $g '参数/校准下发' 6.9 5.08 3.70 1.80 0.34 'left'

    # MQTT上报: 2.4G top -> OneNET bottom
    Draw-Poly $g @(@(6.98, 4.10), @(6.98, 1.45)) $false $true $false
    Draw-LineText $g 'MQTT 属性上报：' 7.0 3.35 1.50 3.55 0.26 'center'
    Draw-LineText $g '档案整包 184 hex' 7.0 3.35 1.76 3.55 0.26 'center'

    # 移动端 <-> 2.4G (L-shaped, double headed)
    Draw-Poly $g @(@(8.40, 2.68), @(8.22, 2.68), @(8.22, 4.55), @(8.00, 4.55)) $false $true $true

    # mobile notes
    Draw-LineText $g '本地 UDP（DWGC-AP）：参数下发·引导·备份' 6.9 8.40 3.36 5.50 0.34 'left'
    Draw-LineText $g '本地 HTTP 升级：POST /api/ota' 6.9 8.40 3.70 5.50 0.34 'left'

    # 断线判定 <-> 2.4G
    Draw-Poly $g @(@(9.40, 4.95), @(8.00, 4.95)) $false $true $false
    Draw-LineText $g '心跳超时' 6.8 8.32 4.14 1.06 0.34 'center'
    Draw-LineText $g '回中恢复' 6.8 8.32 4.48 1.06 0.34 'center'

    # ADC -> 2.4G ; 三键 -> 2.4G
    Draw-Poly $g @(@(4.70, 6.15), @(4.70, 5.35)) $false $true $false
    Draw-LineText $g '采集（5 ms）' 7.2 4.86 5.42 1.75 0.32 'left'
    Draw-Poly $g @(@(7.60, 6.15), @(7.60, 5.35)) $false $true $false
    Draw-LineText $g '三键状态入帧' 6.9 7.74 5.42 1.62 0.32 'left'

    # OTA note (right of gap C-D)
    Draw-Stack $g 9.40 5.42 4.85 0.62 @(
        @{ t = 'OTA：MQTT 下发 URL/字节数/CRC32'; s = 6.9; b = $false },
        @{ t = '→ 局域网 HTTP 拉包 → 写入备用分区'; s = 6.9; b = $false }) 0.01

    # USB HID output -> host
    Draw-Poly $g @(@(10.675, 7.80), @(10.675, 8.22)) $false $true $false
    Draw-LineText $g '→ 宿主机（Windows 免驱）' 7.0 10.85 7.92 3.50 0.30 'left'

    # ---------- dashed paths ----------
    # OTA: OneNET left -> left margin -> terminal layer label
    Draw-Poly $g @(@(3.30, 0.60), @(2.85, 0.60), @(2.85, 6.95), @(2.00, 6.95)) $true $true $false
    # 换机恢复: archive box right -> right margin -> NVS/备用分区
    Draw-Poly $g @(@(14.25, 0.82), @(14.56, 0.82), @(14.56, 6.95), @(14.25, 6.95)) $true $true $false

    # bottom dashed-line notes
    Draw-LineText $g '换机恢复（右侧虚线）：新终端订阅 MQTT 属性 → 下发 184 hex 整包 → 校验长度/魔数/版本/CRC16 → 写入 NVS' 7.0 0.30 8.86 14.70 0.34 'left'
    Draw-LineText $g 'OTA（左侧虚线）：OneNET 经 MQTT 下发 URL/字节数/CRC32 → 局域网 HTTP 拉包 → 写入终端备用分区' 7.0 0.30 9.18 14.70 0.34 'left'

    # ---------- legend ----------
    $ly = 8.55
    Draw-Poly $g @(@(0.30, $ly), @(0.92, $ly)) $false $true $false 1.1 0.20
    Draw-LineText $g '单向：采集/UDP/MQTT 属性上报' 6.9 1.02 8.40 3.83 0.34 'left'
    Draw-Poly $g @(@(4.95, $ly), @(5.57, $ly)) $false $true $true 1.1 0.20
    Draw-LineText $g '双向：UDP 上报/参数·引导下发' 6.8 5.67 8.40 3.83 0.34 'left'
    Draw-Poly $g @(@(9.70, $ly), @(10.32, $ly)) $true $true $false 1.1 0.20
    Draw-LineText $g '虚线：档案下发 · 换机恢复 · OTA' 6.8 10.42 8.40 4.50 0.34 'left'

    Save-Fig $fig 'new_fig2.png'
}

Make-Fig22


