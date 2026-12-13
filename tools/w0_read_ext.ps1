# w0_read_ext.ps1 —— 只发 c，回读五路极值表（不推杆、不重学）
#
# 用途：板子已上电、行程已采过，想看"四轴到底推到哪"。
#       固件的 # ext 表只有 c 会打印（没有独立的 e 命令，这是 v0.9 的既定行为）。
#       c 会顺手把当前极值写进 NVS，值不变，无副作用。
#
# 用法：先关串口助手，再
#   powershell -ExecutionPolicy Bypass -File D:\DWGC\tools\w0_read_ext.ps1

param([string]$Port = '')

$ErrorActionPreference = 'Stop'
$root = 'D:\DWGC'
$tDir = Join-Path $root '_t'
if (-not (Test-Path -LiteralPath $tDir)) { New-Item -ItemType Directory -Path $tDir | Out-Null }
$logPath = Join-Path $tDir ("w0_ext_{0}.log" -f (Get-Date -Format 'yyyyMMdd_HHmmss'))

function Say([string]$m, [string]$c = 'Gray') {
    Write-Host $m -ForegroundColor $c
    Add-Content -LiteralPath $logPath -Value $m -Encoding utf8
}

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
    else { Say '找不到可用 COM 口，检查是否插原生 USB 口。' 'Red'; exit 1 }
}
Say ("使用串口 : {0}" -f $Port) 'Cyan'

$sp = New-Object System.IO.Ports.SerialPort($Port, 115200, 'None', 8, 'One')
$sp.RtsEnable = $false
$sp.DtrEnable = $false
$sp.ReadTimeout = 400
try { $sp.Open() }
catch {
    Say ("打开失败：{0}" -f $_.Exception.Message) 'Red'
    Say '串口助手还占着端口，先关掉它。' 'Red'
    exit 1
}
Start-Sleep -Milliseconds 300
$sp.DtrEnable = $true
Start-Sleep -Milliseconds 500
$sp.DiscardInBuffer()

function Drain([int]$ms) {
    $out = @()
    $sw = [Diagnostics.Stopwatch]::StartNew()
    while ($sw.ElapsedMilliseconds -lt $ms) {
        try { $l = $sp.ReadLine(); if ($null -ne $l -and $l.Trim().Length -gt 0) { $out += $l.Trim() } } catch { }
    }
    return $out
}

Say '' 
Say '确认：五路都松手回中、板子静止。发 c 回读极值……' 'DarkGray'
Start-Sleep -Seconds 1
$sp.DiscardInBuffer()
$sp.Write('c')
Start-Sleep -Milliseconds 400
$lines = Drain 1800

$ext = @{}
foreach ($l in $lines) {
    Add-Content -LiteralPath $logPath -Value ("  | " + $l) -Encoding utf8
    if ($l -match '#\s*ext\s+(\w+):\s*(\d+)\.\.(\d+)\s*mV') {
        $ext[$matches[1]] = [pscustomobject]@{ Lo = [int]$matches[2]; Hi = [int]$matches[3] }
    }
    if ($l -match '#\s*ext\s+(\w+):\s*span\s+(\d+)') {
        $ext[$matches[1]] = [pscustomobject]@{ Lo = -1; Hi = [int]$matches[2] }
    }
    if ($l -match 'calibrated center') { Say ("  " + $l) 'DarkGray' }
    if ($l -match 'nvs: saved') { Say ("  " + $l) 'DarkGray' }
}

Say ''
Say '========== 极值表 ==========' 'Cyan'
foreach ($a in @('LX', 'LY', 'RX', 'RY', 'TRIG')) {
    if (-not $ext.ContainsKey($a)) { Say ("  {0,-5} 没回读到" -f $a) 'Yellow'; continue }
    $e = $ext[$a]
    if ($e.Lo -lt 0) {
        Say ("  {0,-5} span {1} mV 太小 → 固件按标称 0/3100 处理" -f $a, $e.Hi) 'Red'
        continue
    }
    $v = '满载 OK'
    if ($e.Lo -gt 150 -and $e.Hi -ge 3000) { $v = '下端没到底' }
    elseif ($e.Lo -le 150 -and $e.Hi -lt 3000) { $v = '上端没到底' }
    elseif ($e.Lo -gt 150 -and $e.Hi -lt 3000) { $v = '两端都不足' }
    Say ("  {0,-5} {1,5} .. {2,5} mV   span {3,5}   {4}" -f $a, $e.Lo, $e.Hi, ($e.Hi - $e.Lo), $v) 'White'
}

Say ''
Say ("原始日志：{0}" -f $logPath) 'Cyan'
$sp.DtrEnable = $false
$sp.Close()
$sp.Dispose()
