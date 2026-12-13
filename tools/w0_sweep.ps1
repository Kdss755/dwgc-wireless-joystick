# w0_sweep.ps1 —— 第 0 波：导向式满行程扫描 + 极值回读
#
# 目的：用 10 个端点重学五路行程，脚本自动在每一步后发 'e' 回读极值，
#       全过程落盘到 _t\w0_sweep_<时间戳>.log，供事后逐行核对，不用截图。
#
# 用法：
#   1) 先关掉串口助手（端口独占，不关会报"拒绝访问"）
#   2) powershell -ExecutionPolicy Bypass -File D:\DWGC\tools\w0_sweep.ps1
#   3) 按屏幕提示推杆，每步保持 4 秒
#   4) 跑完看最后那张表；十个端点都对，再自己按 c 写 NVS
#
# 关键时序（踩过的坑，别改）：
#   ESP32-S3 原生 USB 是 TinyUSB CDC，主机不拉 DTR 固件一个字节都不发；
#   但 DTR 在 Open 之前就是高，会被 USB-JTAG 当成复位时序送进下载模式。
#   正确顺序：DTR/RTS 都先低 → Open → 300 ms → DTR 拉高 → 400 ms。

param(
    [string]$Port = '',
    [int]$HoldSec = 4
)

$ErrorActionPreference = 'Stop'
$root = 'D:\DWGC'
$tDir = Join-Path $root '_t'
if (-not (Test-Path -LiteralPath $tDir)) { New-Item -ItemType Directory -Path $tDir | Out-Null }
$logPath = Join-Path $tDir ("w0_sweep_{0}.log" -f (Get-Date -Format 'yyyyMMdd_HHmmss'))

function Say([string]$msg, [string]$color = 'Gray') {
    Write-Host $msg -ForegroundColor $color
    Add-Content -LiteralPath $logPath -Value $msg -Encoding utf8
}

# ---- 选口 ----
if (-not $Port) {
    $live = @([System.IO.Ports.SerialPort]::GetPortNames())
    $pnp = @(Get-CimInstance Win32_PnPEntity -ErrorAction SilentlyContinue |
             Where-Object { $_.DeviceID -match 'VID_303A' -and $_.Status -eq 'OK' })
    $cand = @()
    foreach ($d in $pnp) {
        if ($d.Name -match '\((COM\d+)\)' -and $live -contains $matches[1]) { $cand += $matches[1] }
    }
    if ($cand.Count -ge 1) { $Port = $cand[0] }
    elseif ($live.Count -ge 1) { $Port = $live[0] }
    else { Say '找不到可用 COM 口：检查 USB 是否插在原生 USB 口（不是 CH343 烧录口）。' 'Red'; exit 1 }
}
Say ("使用串口 : {0}" -f $Port) 'Cyan'
Say ("日志文件 : {0}" -f $logPath) 'Cyan'

# ---- 开端口 ----
$sp = New-Object System.IO.Ports.SerialPort($Port, 115200, 'None', 8, 'One')
$sp.RtsEnable = $false
$sp.DtrEnable = $false
$sp.ReadTimeout = 400
try { $sp.Open() }
catch {
    Say ("打开失败：{0}" -f $_.Exception.Message) 'Red'
    Say '最常见原因是串口助手还开着，端口被独占。关掉它再跑。' 'Red'
    exit 1
}
Start-Sleep -Milliseconds 300
$sp.DtrEnable = $true
Start-Sleep -Milliseconds 400
$sp.DiscardInBuffer()

function Drain([int]$ms) {
    $lines = @()
    $sw = [Diagnostics.Stopwatch]::StartNew()
    while ($sw.ElapsedMilliseconds -lt $ms) {
        try {
            $l = $sp.ReadLine()
            if ($null -ne $l) {
                $t = $l.Trim()
                if ($t.Length -gt 0) { $lines += $t }
            }
        } catch { }
    }
    return $lines
}

function SendCmd([string]$cmd, [int]$waitMs = 700) {
    $sp.DiscardInBuffer()
    $sp.Write($cmd)
    Start-Sleep -Milliseconds 250
    return (Drain $waitMs)
}

# ---- 热身：确认有数据 ----
Say ''
Say '--- 预热 2 s，确认串口有数据 ---' 'DarkGray'
$warm = Drain 2000
if ($warm.Count -eq 0) {
    Say '预热 2 s 没收到任何字节。排查：物料是否在跑、是否插的原生 USB 口、' 'Yellow'
    Say 'DTR 时序是否被别的工具干扰（有的串口助手会抢 DTR）。' 'Yellow'
} else {
    foreach ($l in $warm) { Add-Content -LiteralPath $logPath -Value ("  | " + $l) -Encoding utf8 }
    Say ("收到 {0} 行，正常。" -f $warm.Count) 'Green'
}

# ---- 清极值，重新学 ----
Say ''
Say '--- 发 r：清空极值，重新学习 ---' 'DarkGray'
$r = SendCmd 'r' 600
foreach ($l in $r) { Say ("  | " + $l) 'DarkGray' }

# ---- 十个端点 ----
$steps = @(
    @{ ax = 'LX';   dir = '左摇杆 X 推到最左' },
    @{ ax = 'LX';   dir = '左摇杆 X 推到最右' },
    @{ ax = 'LY';   dir = '左摇杆 Y 推到最上' },
    @{ ax = 'LY';   dir = '左摇杆 Y 推到最下' },
    @{ ax = 'RX';   dir = '右摇杆 X 推到最左' },
    @{ ax = 'RX';   dir = '右摇杆 X 推到最右' },
    @{ ax = 'RY';   dir = '右摇杆 Y 推到最上' },
    @{ ax = 'RY';   dir = '右摇杆 Y 推到最下' },
    @{ ax = 'TRIG'; dir = '扳机往【推下】方向压到底（TRIGGER_INVERT=0，推下为正）' },
    @{ ax = 'TRIG'; dir = '扳机往【上抬】方向回到底' }
)

$ext = @{}
$i = 0
foreach ($s in $steps) {
    $i++
    Say ''
    Say ("[{0}/{1}] 把 {2}" -f $i, $steps.Count, $s.dir) 'White'
    Say ("      保持 {0} 秒……" -f $HoldSec) 'DarkGray'
    Start-Sleep -Seconds $HoldSec
    $lines = Drain 300
    foreach ($l in $lines) {
        Add-Content -LiteralPath $logPath -Value ("  | " + $l) -Encoding utf8
    }
}

# ---- 回中后停 3 s，看静止底噪 ----
Say ''
Say '--- 松手回中，静置 3 s 后发 c：写 NVS 并回读极值表 ---' 'DarkGray'
Start-Sleep -Seconds 3
$idle = SendCmd 'c' 1600
foreach ($l in $idle) {
    Add-Content -LiteralPath $logPath -Value ("  | " + $l) -Encoding utf8
    if ($l -match '#\s*ext\s+(\w+):\s*(\d+)\.\.(\d+)\s*mV') {
        $ext[$matches[1]] = [pscustomobject]@{ Lo = [int]$matches[2]; Hi = [int]$matches[3] }
    }
}

# ---- 汇总 ----
Say ''
Say '========== 极值汇总（判据：四轴 0..3135 左右才算推满）==========' 'Cyan'
$order = @('LX', 'LY', 'RX', 'RY', 'TRIG')
foreach ($a in $order) {
    if ($ext.ContainsKey($a)) {
        $e = $ext[$a]
        $verdict = '待核'
        if ($a -eq 'TRIG') {
            if ($e.Lo -le 100 -and $e.Hi -ge 3100) { $verdict = '满载 OK' }
            elseif ($e.Hi -ge 3100) { $verdict = '上端 OK，下端没到底' }
            else { $verdict = '两端都不足' }
        } else {
            if ($e.Lo -le 100 -and $e.Hi -ge 3100) { $verdict = '满载 OK' }
            elseif ($e.Lo -gt 100 -and $e.Hi -ge 3100) { $verdict = '下端没到底' }
            elseif ($e.Lo -le 100 -and $e.Hi -lt 3100) { $verdict = '上端没到底' }
            else { $verdict = '两端都不足' }
        }
        Say ("  {0,-5} {1,5} .. {2,5} mV   span {3,5}   {4}" -f $a, $e.Lo, $e.Hi, ($e.Hi - $e.Lo), $verdict) 'White'
    } else {
        Say ("  {0,-5} 无数据" -f $a) 'Yellow'
    }
}

Say ''
Say '十个端点都对之后再自己按 c 写 NVS（脚本不代按，避免把没推满的极值写进去）。' 'Yellow'
Say ("原始日志：{0}" -f $logPath) 'Cyan'

$sp.DtrEnable = $false
$sp.Close()
$sp.Dispose()
