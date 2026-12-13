<#
  软指标补测包（M3 / M4 / M5 / M18 / M19 / M20）—— 2026-12-12 夜
  ============================================================================
  这几项的共性：不用仪器、不用动手量尺，只用串口 + 上位机就能出数。
  M17（断线回中）不在本包内，见文末"人工一步"。

  Stage serial（只需要板子插 USB，不用联网）
    · M3  ADC 有效位数：满偏段每通道 (max−min) mV 折算码值，判 ≥1024 码（≥10 bit）
    · M4  未校准中位偏差：静置 10 s 均值与理论中位 1650 mV 之差，判 ≤5% 满量程（3100 mV）

  Stage udp（电脑要先连上 DWGC-AP，脚本只读，不切网）
    · M5  校准后中位偏差：静置段输出轴值均值，判 ≤1% 满量程（摇杆 2000 / 扳机 1000）
    · M18 心跳周期：心跳帧到达间隔，判 100 ± 10 ms
    · M19 带宽：数据帧 + 心跳帧总字节 / 时长，判 ≤1.8 kB/s
    · M20 上位机重绘率：DWGC_Host 每秒真实 paint 次数，判 ≥60 fps

  用法：
    pwsh -File m_soft_batch.ps1            # 交互选择
    pwsh -File m_soft_batch.ps1 -Stage serial
    pwsh -File m_soft_batch.ps1 -Stage udp
    pwsh -File m_soft_batch.ps1 -Stage all
#>

param(
    [ValidateSet('', 'serial', 'udp', 'all')]
    [string] $Stage = '',
    [string] $Port  = '',
    [int]    $StillSec = 20,      # 静置/满偏各采多久
    [int]    $UdpSec   = 30,      # UDP 收包时长
    [int]    $PaintSec = 20       # 上位机重绘统计时长
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$root = 'D:\DWGC'
$tDir = Join-Path $root '_t'
$hostExe = Join-Path $root 'host\DWGC_Host\build\DWGC_Host.exe'
if (-not (Test-Path -LiteralPath $tDir)) { New-Item -ItemType Directory -Path $tDir | Out-Null }
$stamp = Get-Date -Format 'yyyyMMdd_HHmm'
$report = New-Object System.Collections.Generic.List[string]

function Say([string]$m, [string]$c = 'Gray') { Write-Host $m -ForegroundColor $c }
function Head([string]$m) { Write-Host ''; Say ('  ' + ('=' * 62)) Cyan; Say ("  $m") Cyan; Say ('  ' + ('=' * 62)) Cyan }
function Note([string]$m) { $report.Add($m); }

# ---------------------------------------------------------------- 串口工具
function Find-Port {
    $cand = @()
    Get-CimInstance Win32_PnPEntity | Where-Object { $_.Name -match 'COM\d+' -and $_.Status -eq 'OK' } | ForEach-Object {
        if ($_.Name -match '\((COM\d+)\)') {
            $c = $Matches[1]
            if ([System.IO.Ports.SerialPort]::GetPortNames() -contains $c) {
                $cand += [pscustomobject]@{ Port = $c; Name = $_.Name }
            }
        }
    }
    $native = $cand | Where-Object { $_.Name -notmatch 'CH343' } | Select-Object -First 1
    if (-not $native) { $native = $cand | Select-Object -First 1 }
    if (-not $native) { return $null }
    return $native
}

function Open-Serial([string]$p) {
    $sp = New-Object System.IO.Ports.SerialPort($p, 115200, 'None', 8, 'One')
    $sp.ReadTimeout = 300
    $sp.DtrEnable = $false; $sp.RtsEnable = $false
    $sp.Open(); Start-Sleep -Milliseconds 300; $sp.DtrEnable = $true
    Start-Sleep -Milliseconds 400
    return $sp
}

# 采一段串口 CSV，返回 @{ rows = 数组(每行 9 字段); echo = 所有非 CSV 行 }
function Capture-Csv([System.IO.Ports.SerialPort]$sp, [int]$sec) {
    $rows = @()
    $echo = @()
    $end = (Get-Date).AddSeconds($sec)
    $tick = (Get-Date).AddSeconds(5)
    while ((Get-Date) -lt $end) {
        try { $l = $sp.ReadLine() } catch { continue }
        if (-not $l) { continue }
        $l = $l.Trim()
        if ($l.StartsWith('#')) { $echo += $l; continue }
        $f = $l.Split(',')
        if ($f.Length -ge 9 -and $f[0] -match '^\d+$') { $rows += , $f }
        if ((Get-Date) -gt $tick) { Say ("    还剩 {0} s，已采 {1} 行" -f [int]($end - (Get-Date)).TotalSeconds, $rows.Count) DarkGray; $tick = (Get-Date).AddSeconds(5) }
    }
    return @{ rows = $rows; echo = $echo }
}

function Axis-Stats($rows, [int]$idx) {
    $vals = @()
    foreach ($r in $rows) { $v = 0.0; if ([double]::TryParse($r[$idx], [ref]$v)) { $vals += $v } }
    if ($vals.Count -eq 0) { return $null }
    $m = ($vals | Measure-Object -Average).Average
    $mn = ($vals | Measure-Object -Minimum).Minimum
    $mx = ($vals | Measure-Object -Maximum).Maximum
    return [pscustomobject]@{ N = $vals.Count; Mean = $m; Min = $mn; Max = $mx; Span = ($mx - $mn) }
}

# ---------------------------------------------------------------- Stage serial
function Run-Serial {
    Head 'Stage serial —— M3 有效位数 / M4 未校准中位偏差'

    $p = if ($Port) { [pscustomobject]@{ Port = $Port; Name = $Port } } else { Find-Port }
    if (-not $p) { Say '没找到串口。插好原生 USB 口（VID_303A，COM 号随插拔变）再跑。' Red; return }
    Say ("串口 {0}（{1}）" -f $p.Port, $p.Name) Green

    $sp = Open-Serial $p.Port
    try {
        $sp.Write('q'); Start-Sleep -Milliseconds 300
        $probe = @()
        $e = (Get-Date).AddSeconds(2)
        while ((Get-Date) -lt $e) { try { $l = $sp.ReadLine(); if ($l) { $probe += $l.Trim() } } catch { } }
        $csvLine = $probe | Where-Object { $_ -match '^# csv=' } | Select-Object -Last 1
        Say ("  {0}" -f $(if ($csvLine) { $csvLine } else { '（没看到 csv 回显）' })) DarkGray
        if ($csvLine -match 'off') { $sp.Write('q'); Start-Sleep -Milliseconds 400 }
        Say '  CSV 已开（50 Hz）。下面两段采集间不要动串口。' Green

        Say ''
        Say ("① 请松手、整机静置 {0} s —— 现在开始（不要碰摇杆/扳机）" -f $StillSec) Yellow
        $still = Capture-Csv $sp $StillSec

        Say ''
        Say ("② 请把左右摇杆各推到底画一圈、扳机推到两端，持续 {0} s —— 现在开始" -f $StillSec) Yellow
        $full = Capture-Csv $sp $StillSec

        $sp.Write('q')   # 采完把 CSV 关掉，别拖慢主循环
    } finally {
        $sp.DtrEnable = $false; $sp.Close()
    }

    if ($still.rows.Count -lt 100 -or $full.rows.Count -lt 100) {
        Say ("采到的行数太少（静置 {0} / 满偏 {1}），检查 CSV 是否真的开了" -f $still.rows.Count, $full.rows.Count) Red
        return
    }

    $names = @('LX', 'LY', 'RX', 'RY', 'TRIG')
    $idx = @(1, 2, 3, 4, 5)

    Say ''
    Say '  ---------------- M3 ADC 有效位数（满偏段）----------------' Cyan
    Say ("  {0,-5} {1,10} {2,10} {3,10} {4,10} {5,8}  {6}" -f '通道', 'min mV', 'max mV', 'span mV', '码值', 'bit', '判定')
    $m3ok = $true
    for ($i = 0; $i -lt 5; $i++) {
        $s = Axis-Stats $full.rows $idx[$i]
        if ($null -eq $s) { continue }
        $codes = $s.Span / 3300.0 * 4095.0
        $bits = if ($codes -gt 0) { [math]::Log($codes, 2) } else { 0 }
        $ok = $codes -ge 1024
        if (-not $ok) { $m3ok = $false }
        Say ("  {0,-5} {1,10:N0} {2,10:N0} {3,10:N0} {4,10:N0} {5,8:N2}  {6}" -f `
                $names[$i], $s.Min, $s.Max, $s.Span, $codes, $bits, $(if ($ok) { '达标' } else { '不足 1024 码' })) `
            $(if ($ok) { 'Gray' } else { 'Yellow' })
        Note ("M3 {0}: span {1:N0} mV = {2:N0} 码 = {3:N2} bit {4}" -f $names[$i], $s.Span, $codes, $bits, $(if ($ok) { 'OK' } else { '不足' }))
    }
    Say ''
    if ($m3ok) { Say '  M3 判定：全部通道 ≥1024 码（≥10 bit），达标' Green }
    else { Say '  M3 判定：有通道不到 1024 码，先检查推杆是否真到底（未推到底会低估跨度）' Yellow }
    Note ("M3 总体: " + $(if ($m3ok) { '达标' } else { '存在不足通道' }))

    Say ''
    Say '  ---------------- M4 未校准中位偏差（静置段）----------------' Cyan
    Say ("  {0,-5} {1,10} {2,10} {3,12}  {4}" -f '通道', '均值 mV', '理论中位', '偏差 %FS', '判定')
    $worst = 0.0
    for ($i = 0; $i -lt 5; $i++) {
        $s = Axis-Stats $still.rows $idx[$i]
        if ($null -eq $s) { continue }
        $ref = if ($i -eq 4) { 1666.0 } else { 1650.0 }   # 扳机取 12-12 实测中位
        $dev = [math]::Abs($s.Mean - $ref) / 3100.0 * 100.0
        if ($dev -gt $worst) { $worst = $dev }
        $ok = $dev -le 5.0
        Say ("  {0,-5} {1,10:N0} {2,10:N0} {3,12:N2}  {4}" -f $names[$i], $s.Mean, $ref, $dev, $(if ($ok) { '达标' } else { '超 5%' })) `
            $(if ($ok) { 'Gray' } else { 'Yellow' })
        Note ("M4 {0}: 均值 {1:N0} mV，对 {2:N0} 偏 {3:N2}%FS {4}" -f $names[$i], $s.Mean, $ref, $dev, $(if ($ok) { 'OK' } else { '超限' }))
    }
    Say ''
    if ($worst -le 5.0) { Say ("  M4 判定：最差 {0:N2}% FS，达标（≤5%）" -f $worst) Green }
    else { Say ("  M4 判定：最差 {0:N2}% FS，超限；先按 z 重取中位再测一次" -f $worst) Yellow }
    Note ("M4 最差: {0:N2}%FS" -f $worst)

    Say ''
    Say ("  原始数据：静置 {0} 行、满偏 {1} 行（未落盘，需要留档告诉我，我加落盘）" -f $still.rows.Count, $full.rows.Count) DarkGray
}

# ---------------------------------------------------------------- Stage udp
function Run-Udp {
    Head 'Stage udp —— M5 校准后中位 / M18 心跳 / M19 带宽 / M20 重绘率'

    $ip = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
          Where-Object { $_.IPAddress -like '192.168.4.*' } | Select-Object -First 1
    if (-not $ip) {
        Say '本机没有 192.168.4.x 地址：先把电脑 Wi-Fi 连到 DWGC-AP（脚本不代你切网）。' Red
        return
    }
    Say ("本机 {0}，板子 192.168.4.1，可以开始" -f $ip.IPAddress) Green

    # ---- 第 1 段：收包 30 s ----
    $csv = Join-Path $tDir ("m5_m18_m19_{0}.csv" -f $stamp)
    Say ''
    Say ("① 开始收包 {0} s：请松手静置，不要碰板子" -f $UdpSec) Yellow
    $py = Start-Process python -ArgumentList (Join-Path $root 'tools\udp_recv.py'), "`"$csv`"", '4210', '--sec', "$UdpSec" `
          -PassThru -WindowStyle Hidden
    # 2026-12-13：改成让 --sec 自己收尾，不再 30 s 到点强杀。
    #   强杀会跳过 finally 里的 th.join()，写盘线程的队列没排空，CSV 只剩表头
    #   （12-13 已因此白丢一整轮 270 帧的抓包）。多等 15 s 兜住收尾时间。
    $py | Wait-Process -Timeout ($UdpSec + 15) -ErrorAction SilentlyContinue
    if (-not $py.HasExited) { Stop-Process -Id $py.Id -Force }
    Start-Sleep -Milliseconds 800

    # udp_recv v0.5 把心跳写成 "<同名>_hb.csv"
    $hb = if ($csv.ToLower().EndsWith('.csv')) { $csv.Substring(0, $csv.Length - 4) + '_hb.csv' } else { $csv + '_hb.csv' }
    $dataRows = @()
    if (Test-Path -LiteralPath $csv) {
        $dataRows = Get-Content -LiteralPath $csv | Select-Object -Skip 1
    }
    Say ("  数据帧 {0} 行，心跳文件 {1}" -f $dataRows.Count, $(if (Test-Path $hb) { '有' } else { '无' })) DarkGray

    # M5：取后 10 s 的轴值均值
    if ($dataRows.Count -gt 100) {
        $tail = $dataRows | Select-Object -Last ([math]::Min($dataRows.Count, 1000))
        $sums = @(0.0, 0.0, 0.0, 0.0, 0.0); $n = 0
        foreach ($l in $tail) {
            $f = $l.Split(',')
            if ($f.Length -lt 8) { continue }
            $n++
            for ($k = 0; $k -lt 5; $k++) { $v = 0.0; if ([double]::TryParse($f[2 + $k], [ref]$v)) { $sums[$k] += $v } }
        }
        if ($n -gt 0) {
            Say ''
            Say '  ---------------- M5 校准后中位偏差（输出轴值）----------------' Cyan
            $names = @('LX', 'LY', 'RX', 'RY', 'TRIG')
            $fulls = @(2000, 2000, 2000, 2000, 1000)
            $worst = 0.0
            for ($k = 0; $k -lt 5; $k++) {
                $mean = $sums[$k] / $n
                $dev = [math]::Abs($mean) / $fulls[$k] * 100.0
                if ($dev -gt $worst) { $worst = $dev }
                Say ("    {0,-5} 均值 {1,8:N1}  偏差 {2,6:N2}% FS  {3}" -f $names[$k], $mean, $dev,
                     $(if ($dev -le 1.0) { '达标' } else { '超 1%' })) $(if ($dev -le 1.0) { 'Gray' } else { 'Yellow' })
                Note ("M5 {0}: 均值 {1:N1}，{2:N2}%FS" -f $names[$k], $mean, $dev)
            }
            if ($worst -le 1.0) { Say ("  M5 判定：最差 {0:N2}% FS，达标（≤1%）" -f $worst) Green }
            else { Say ("  M5 判定：最差 {0:N2}% FS，超限；注意扳机慢漂会顶高这一项" -f $worst) Yellow }
            Note ("M5 最差 {0:N2}%FS" -f $worst)
        }
    }

    # M18 / M19：心跳文件
    if (Test-Path -LiteralPath $hb) {
        $rows = Get-Content -LiteralPath $hb | Select-Object -Skip 1
        $ts = @()
        foreach ($l in $rows) { $f = $l.Split(','); if ($f.Length -ge 1) { $v = 0.0; if ([double]::TryParse($f[0], [ref]$v)) { $ts += $v } } }
        $gaps = @()
        for ($i = 1; $i -lt $ts.Count; $i++) {
            $g = $ts[$i] - $ts[$i - 1]
            if ($g -lt 1000) { $gaps += $g }     # >1 s 视为停发/重连，不入统计
        }
        if ($gaps.Count -ge 5) {
            $avg = ($gaps | Measure-Object -Average).Average
            $mn = ($gaps | Measure-Object -Minimum).Minimum
            $mx = ($gaps | Measure-Object -Maximum).Maximum
            $ok = ([math]::Abs($avg - 100) -le 10) -and ($mn -ge 90) -and ($mx -le 110)
            Say ''
            Say ("  M18 心跳周期：平均 {0:N2} ms（{1:N2}—{2:N2}，{3} 个间隔）→ {4}" -f $avg, $mn, $mx, $gaps.Count,
                 $(if ($ok) { '达标（100±10）' } else { '未达标/需复核' })) $(if ($ok) { 'Green' } else { 'Yellow' })
            Note ("M18 平均 {0:N2} ms，{1:N2}—{2:N2}，n={3}，{4}" -f $avg, $mn, $mx, $gaps.Count, $(if ($ok) { 'OK' } else { '未达' }))
        } else {
            Say '  M18 心跳间隔样本不足，先确认板子在线、上位机/收包脚本在收' Yellow
        }

        if ($ts.Count -ge 2) {
            $dur = ($ts[-1] - $ts[0]) / 1000.0
            $bytes = ($dataRows.Count + $ts.Count) * 16
            $kbps = $bytes / $dur / 1000.0
            $ok = $kbps -le 1.8
            Say ("  M19 带宽：{0:N2} kB/s（{1} B / {2:N1} s，数据 {3} + 心跳 {4} 帧）→ {5}" -f `
                 $kbps, $bytes, $dur, $dataRows.Count, $ts.Count, $(if ($ok) { '达标（≤1.8）' } else { '超限' })) `
                $(if ($ok) { 'Green' } else { 'Yellow' })
            Note ("M19 {0:N2} kB/s {1}" -f $kbps, $(if ($ok) { 'OK' } else { '超限' }))
        }
    } else {
        Say '  没生成心跳 CSV：确认 udp_recv.py 是 v0.5（能写 *_hb.csv）' Yellow
    }

    # ---- 第 2 段：上位机重绘率 ----
    if (-not (Test-Path -LiteralPath $hostExe)) {
        Say ("没找到 {0}，跳过 M20" -f $hostExe) Yellow
        return
    }
    Say ''
    Say ("② 启动上位机统计重绘率 {0} s（窗口会自己弹出来，别最小化）" -f $PaintSec) Yellow
    $log = Join-Path $tDir ("m20_paint_{0}.log" -f $stamp)
    $hp = Start-Process $hostExe -PassThru -RedirectStandardOutput $log
    Start-Sleep -Seconds $PaintSec
    if (-not $hp.HasExited) { Stop-Process -Id $hp.Id -Force }
    Start-Sleep -Milliseconds 500

    $vals = @()
    if (Test-Path -LiteralPath $log) {
        foreach ($l in (Get-Content -LiteralPath $log)) {
            if ($l -match 'paint\s+([\d.]+)\s+Hz') { $vals += [double]$Matches[1] }
        }
    }
    if ($vals.Count -ge 3) {
        $avg = ($vals | Measure-Object -Average).Average
        $mn = ($vals | Measure-Object -Minimum).Minimum
        $ok = $avg -ge 60
        Say ''
        Say ("  M20 上位机重绘：平均 {0:N1} Hz（最低 {1:N1} Hz，{2} 个采样秒）→ {3}" -f $avg, $mn, $vals.Count,
             $(if ($ok) { '达标（≥60）' } else { '未达标' })) $(if ($ok) { 'Green' } else { 'Yellow' })
        Note ("M20 平均 {0:N1} Hz，最低 {1:N1}，n={2}，{3}" -f $avg, $mn, $vals.Count, $(if ($ok) { 'OK' } else { '未达' }))
        if ($avg -lt 60) { Say '  重绘率取决于每帧都 update()：若掉到 50 左右，是 Qt 按事件合并重绘，需在报告里说明口径' Yellow }
    } else {
        Say '  没抓到 paint 行：确认用的是刚编的 v0.5 上位机（build\DWGC_Host.exe）' Yellow
    }
    Note ("数据文件: $csv")
    Note ("重绘日志: $log (数据文件 $csv)")
}

# ---------------------------------------------------------------- 主流程
if (-not $Stage) {
    Say ''
    Say '  软指标补测包：' Cyan
    Say '   1) serial —— M3 有效位数、M4 未校准中位（只要板子插 USB）' Gray
    Say '   2) udp    —— M5 校准后中位、M18 心跳、M19 带宽、M20 重绘率（电脑要连 DWGC-AP）' Gray
    Say '   3) all    —— 依次跑上面两组' Gray
    $ans = Read-Host '  选 1 / 2 / 3'
    $Stage = switch ($ans) { '1' { 'serial' } '2' { 'udp' } '3' { 'all' } default { 'serial' } }
}
Say ("  本次执行：$Stage    时间 " + (Get-Date -Format 'HH:mm:ss')) Cyan
Note ("DWGC 软指标补测 $stamp  stage=$Stage")

if ($Stage -eq 'serial' -or $Stage -eq 'all') { Run-Serial }
if ($Stage -eq 'udp'    -or $Stage -eq 'all') { Run-Udp }

$out = Join-Path $tDir ("m_soft_{0}_{1}.txt" -f $Stage, $stamp)
Set-Content -LiteralPath $out -Value ($report -join "`r`n") -Encoding utf8
Say ''
Say ("  结果已存：$out") Green
Say ''
Say '  人工一步（M17 断线回中）：板子连好后，在 Windows「设置 → 蓝牙和其他设备 →' DarkGray
Say '  游戏控制器 → 属性」里看手柄轴；把电脑 Wi-Fi 断 3 s，轴值应在 1 帧内回中，' DarkGray
Say '  恢复后自动跟上。截图存档即可，没有自动采集口子。' DarkGray
Say ''
