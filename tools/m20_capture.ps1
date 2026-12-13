# ============================================================
#  DWGC 第 0 波：M5 / M18 / M19 / M20 一把跑
#  2026-12-13  v1.0
#
#  前置（必须全部满足，否则跑出来是废数据）：
#    1) 电脑已经连上 DWGC-AP，并且拿到 192.168.4.x
#    2) 串口助手已关闭（脚本要独占 COM14）
#    3) 摇杆、扳机全程松开，人不要碰板子
#    4) 上位机窗口弹出后不要最小化、不要被别的窗口挡住
#
#  用法：
#    双击 m_soft_m20.bat
#    或 powershell -ExecutionPolicy Bypass -File D:\DWGC\tools\m20_capture.ps1
#    端口不是 COM14 时：  -ComPort COM16
# ============================================================
param(
    [string]$ComPort = '',
    [int]$UdpSec  = 30,
    [int]$PaintSec = 20
)

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = 'Stop'

$root  = 'D:\DWGC'
$tDir  = Join-Path $root '_t'
$hostExe = Join-Path $root 'host\DWGC_Host\build\DWGC_Host.exe'
$udpPy   = Join-Path $root 'tools\udp_recv.py'
if (-not (Test-Path $tDir)) { New-Item -ItemType Directory -Path $tDir | Out-Null }

$stamp = Get-Date -Format 'MMdd_HHmmss'
$report = @()

function Say([string]$s, [string]$c = 'Gray') {
    Write-Host $s -ForegroundColor $c
    $script:report += $s
}

Say ''
Say '==========================================================' 'Cyan'
Say '  DWGC 第 0 波：M5 / M18 / M19 / M20' 'Cyan'
Say "  开始时间 $(Get-Date -Format 'HH:mm:ss')" 'Cyan'
Say '==========================================================' 'Cyan'

# ---------- 前置 1：确认在 DWGC-AP 上 ----------
$ip = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
      Where-Object { $_.IPAddress -like '192.168.4.*' } | Select-Object -First 1
if (-not $ip) {
    Say ''
    Say '  [中止] 本机没有 192.168.4.x 地址。' 'Red'
    Say '         请先把电脑 Wi-Fi 连到 DWGC-AP，再重跑本脚本。' 'Red'
    Say '         （脚本不代你切网，避免把校园网断掉后切不回来）' 'Red'
    exit 1
}
Say ''
Say ("  本机 {0} → 板子 192.168.4.1，网络 OK" -f $ip.IPAddress) 'Green'

# ---------- 前置 2：找串口 ----------
if (-not $ComPort) {
    $pn = Get-CimInstance Win32_PnPEntity | Where-Object { $_.Name -match 'CH343.*\(COM(\d+)\)' } | Select-Object -First 1
    if ($pn -and $pn.Name -match '(COM\d+)') { $ComPort = $Matches[1] }
    elseif (Test-Path '\\.\COM14') { $ComPort = 'COM14' }
    else {
        Say ''
        Say '  [中止] 没找到 CH343 串口。检查板子是否插在 CH343 那个 USB 口上。' 'Red'
        Say ('         当前可见串口：' + ((Get-CimInstance Win32_PnPEntity |
              Where-Object { $_.Name -match 'COM\d+' }).Name -join ' / ')) 'Red'
        exit 1
    }
}
Say ("  串口 {0}" -f $ComPort) 'Green'

# ---------- 打开串口并关待机（全程不关，防止 DTR 复位把待机又打开）----------
$sp = [System.IO.Ports.SerialPort]::new($ComPort, 115200, 'None', 8, 'One')
$sp.ReadTimeout = 300
try { $sp.Open() } catch {
    Say ''
    Say ("  [中止] {0} 打不开（多半是串口助手还占着）。关掉串口助手再跑。" -f $ComPort) 'Red'
    exit 1
}

try {
    $sp.Write('s')
    $idleLine = ''
    $end = (Get-Date).AddMilliseconds(1500)
    while ((Get-Date) -lt $end) {
        try {
            $l = $sp.ReadLine()
            if ($l -and $l -match '^#\s*idle') { $idleLine = $l.Trim() }
        } catch { }
        Start-Sleep -Milliseconds 5
    }
    if ($idleLine) { Say ("  {0}" -f $idleLine) 'Green' }
    else           { Say '  [警告] 没看到 # idle 回显，待机可能还开着，注意帧率' 'Yellow' }

    # ---------- 第 1 段：收 UDP 包 ----------
    $csv = Join-Path $tDir ("w0_m5m18m19_{0}.csv" -f $stamp)
    $hb  = $csv.Substring(0, $csv.Length - 4) + '_hb.csv'
    $log = Join-Path $tDir ("w0_m5m18m19_{0}_console.txt" -f $stamp)

    Say ''
    Say ("  ① 收包 {0} s —— 现在松手，全程别碰摇杆和扳机" -f $UdpSec) 'Yellow'
    $py = Start-Process python -ArgumentList @($udpPy, "`"$csv`"", '4210', '--sec', "$UdpSec") `
          -PassThru -NoNewWindow -RedirectStandardOutput $log -RedirectStandardError "$log.err"
    $py | Wait-Process -Timeout ($UdpSec + 45) -ErrorAction SilentlyContinue
    if (-not $py.HasExited) { Stop-Process -Id $py.Id -Force }
    Start-Sleep -Milliseconds 500

    if (Test-Path $log) { foreach ($l in (Get-Content $log)) { Say ("    " + $l) 'DarkGray' } }

    # ---------- 解析 CSV ----------
    if (-not (Test-Path $csv)) { Say '  [失败] 没生成 CSV' 'Red'; exit 1 }
    $rows = @(Get-Content -LiteralPath $csv | Select-Object -Skip 1 | Where-Object { $_ -and $_.Split(',').Length -ge 11 })
    Say ''
    Say ("  收到数据帧 {0} 行" -f $rows.Count) 'DarkGray'
    if ($rows.Count -lt 100) { Say '  [失败] 帧数太少（<100），本次作废，重跑' 'Red'; exit 1 }

    $f0 = $rows[0].Split(',')
    $fl = $rows[-1].Split(',')
    $dur = ([double]$fl[10] - [double]$f0[10]) / 1000.0
    $fps = $rows.Count / $dur

    Say ''
    Say '  ---------------- 帧率（有效性门限）----------------' 'Cyan'
    Say ("    {0} 帧 / {1:N2} s = {2:N2} fps" -f $rows.Count, $dur, $fps) 'Gray'
    if ($fps -lt 90) {
        Say '  [作废] 帧率 < 90 fps：板子中途进了待机或掉线。' 'Red'
        Say '         本次数据不能用来判 M18 / M19（发得少会显得很省、很短）。' 'Red'
        Say '         重跑前确认：串口发 s 后看到 # idle: off、电脑确认连 192.168.4.x。' 'Red'
        exit 2
    }
    Say '    帧率正常，M18 / M19 判定有效' 'Green'

    # ---------- M5：末尾 1000 行的轴值均值 ----------
    $tail = $rows | Select-Object -Last ([math]::Min($rows.Count, 1000))
    $names = @('LX','LY','RX','RY','TRIG')
    $fulls = @(2000,2000,2000,2000,1000)
    $sums = @(0.0)*5; $n = 0
    foreach ($l in $tail) {
        $f = $l.Split(',')
        $n++
        for ($k = 0; $k -lt 5; $k++) { $sums[$k] += [double]$f[2 + $k] }
    }
    Say ''
    Say '  ---------------- M5 校准后中位偏差（输出轴值）----------------' 'Cyan'
    Say ("    {0,-5} {1,10} {2,10} {3}" -f '通道','均值','偏差%FS','判定') 'Gray'
    $worst = 0.0
    for ($k = 0; $k -lt 5; $k++) {
        $mean = $sums[$k] / $n
        $dev  = [math]::Abs($mean) / $fulls[$k] * 100.0
        if ($dev -gt $worst) { $worst = $dev }
        Say ("    {0,-5} {1,10:N1} {2,10:N2} {3}" -f $names[$k], $mean, $dev,
             $(if ($dev -le 1.0) { '达标' } else { '超 1%' })) $(if ($dev -le 1.0) { 'Green' } else { 'Yellow' })
    }
    Say ("    M5 判定：最差 {0:N2}% FS → {1}" -f $worst, $(if ($worst -le 1.0) { '达标（≤1%）' } else { '未达标' })) `
        $(if ($worst -le 1.0) { 'Green' } else { 'Yellow' })

    # ---------- M18 / M19：心跳文件 ----------
    # 2026-12-13 修正：M18 判的是「设备发送周期」，必须用设备自己的 uptime_ms(第 3 列)。
    #   原来按 t_mono_ms(第 1 列，收包到达时间) 算，等于把 Wi-Fi 排队抖动算进指标，
    #   19:07 那一轮 300 个间隔全等于 100 ms，却被 2 个到达异常(86.0 / 111.2 ms)判成「未达标」。
    #   到达侧只作参考值打印，不参与判定。
    if (Test-Path $hb) {
        $hrows = @(Get-Content -LiteralPath $hb | Select-Object -Skip 1 | Where-Object { $_ -and $_.Split(',').Length -ge 3 })
        $ts = @(); $up = @()
        foreach ($l in $hrows) { $f = $l.Split(','); $ts += [double]$f[0]; $up += [double]$f[2] }

        $devGaps = @(); for ($i = 1; $i -lt $up.Count; $i++) { $g = $up[$i] - $up[$i-1]; if ($g -lt 5000) { $devGaps += $g } }
        $arrGaps = @(); for ($i = 1; $i -lt $ts.Count; $i++) { $g = $ts[$i] - $ts[$i-1]; if ($g -lt 1000) { $arrGaps += $g } }

        Say ''
        Say '  ---------------- M18 心跳周期 ----------------' 'Cyan'
        if ($devGaps.Count -ge 5) {
            $avg = ($devGaps | Measure-Object -Average).Average
            $mn  = ($devGaps | Measure-Object -Minimum).Minimum
            $mx  = ($devGaps | Measure-Object -Maximum).Maximum
            $ok  = ([math]::Abs($avg - 100) -le 10) -and ($mn -ge 90) -and ($mx -le 110)
            Say ("    设备侧 uptime 间隔：平均 {0:N2} ms（{1:N0} — {2:N0}，{3} 个）→ {4}" -f $avg,$mn,$mx,$devGaps.Count,
                 $(if ($ok) { '达标（100±10）' } else { '未达标' })) $(if ($ok) { 'Green' } else { 'Yellow' })
            if ($arrGaps.Count -ge 5) {
                $aAvg = ($arrGaps | Measure-Object -Average).Average
                $aMn  = ($arrGaps | Measure-Object -Minimum).Minimum
                $aMx  = ($arrGaps | Measure-Object -Maximum).Maximum
                $outN = @($arrGaps | Where-Object { $_ -lt 90 -or $_ -gt 110 }).Count
                Say ("    到达侧参考（不计入判定）：平均 {0:N2} ms，{1:N2} — {2:N2}，越 ±10 ms 的有 {3}/{4}" -f `
                     $aAvg,$aMn,$aMx,$outN,$arrGaps.Count) 'DarkGray'
            }
        } else { Say '    心跳样本不足，本次不判 M18' 'Yellow' }

        Say ''
        Say '  ---------------- M19 带宽 ----------------' 'Cyan'
        if ($ts.Count -ge 2) {
            $hdur  = ($ts[-1] - $ts[0]) / 1000.0
            $bytes = ($rows.Count + $ts.Count) * 16
            $kbps  = $bytes / $hdur / 1000.0
            $ok    = $kbps -le 1.8
            Say ("    {0:N2} kB/s（{1} B / {2:N1} s，数据 {3} + 心跳 {4} 帧）→ {5}" -f $kbps,$bytes,$hdur,$rows.Count,$ts.Count,
                 $(if ($ok) { '达标（≤1.8）' } else { '超限' })) $(if ($ok) { 'Green' } else { 'Yellow' })
        }
    } else { Say '    没生成心跳 CSV，本次不判 M18 / M19' 'Yellow' }
}
finally {
    if ($sp -and $sp.IsOpen) { $sp.Close() }
}

# ---------- 第 2 段：上位机重绘率（M20）----------
Say ''
if (-not (Test-Path $hostExe)) { Say ("  [跳过] 找不到 {0}" -f $hostExe) 'Yellow' }

if (Test-Path $hostExe) {
    Say ("  ② 拉起上位机统计重绘率 {0} s —— 窗口会弹出来，别最小化、别遮住" -f $PaintSec) 'Yellow'
    $plog = Join-Path $tDir ("w0_m20_paint_{0}.txt" -f $stamp)
    $hp = Start-Process $hostExe -PassThru -WorkingDirectory (Split-Path $hostExe) -RedirectStandardOutput $plog
    Start-Sleep -Seconds $PaintSec
    if (-not $hp.HasExited) { Stop-Process -Id $hp.Id -Force }
    Start-Sleep -Milliseconds 500

    $vals = @()
    if (Test-Path $plog) {
        foreach ($l in (Get-Content $plog)) { if ($l -match 'paint\s+([\d.]+)\s+Hz') { $vals += [double]$Matches[1] } }
    }
    Say ''
    Say '  ---------------- M20 上位机重绘率 ----------------' 'Cyan'
    if ($vals.Count -ge 3) {
        $avg = ($vals | Measure-Object -Average).Average
        $mn  = ($vals | Measure-Object -Minimum).Minimum
        $ok  = $avg -ge 60
        Say ("    平均 {0:N1} Hz（最低 {1:N1} Hz，{2} 个采样秒）→ {3}" -f $avg,$mn,$vals.Count,
             $(if ($ok) { '达标（≥60）' } else { '未达标' })) $(if ($ok) { 'Green' } else { 'Yellow' })
        if (-not $ok) { Say '    掉到 50 左右通常是 Qt 按事件合并重绘，报告里要说明口径' 'Yellow' }
    } else {
        Say '    没抓到 paint 行，本次不判 M20' 'Yellow'
        if (Test-Path $plog) { Say ('    日志前几行：' + ((Get-Content $plog -TotalCount 5) -join ' | ')) 'DarkGray' }
    }
}

$out = Join-Path $tDir ("w0_m20_result_{0}.txt" -f $stamp)
Set-Content -LiteralPath $out -Value ($report -join "`r`n") -Encoding utf8
Say ''
Say ("  结果已存：{0}" -f $out) 'Green'
Say '  把这个 txt 和 CSV 发给我，我写进台账。' 'Cyan'
Say ''
