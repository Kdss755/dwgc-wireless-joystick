# M28 深睡与唤醒 —— 串口侧采集（进睡确认 + 唤醒后自检）
# 用法：
#   pwsh -File D:\DWGC\tools\m28_sleep_wake.ps1
#   pwsh -File D:\DWGC\tools\m28_sleep_wake.ps1 -Port COM7
#
# 本脚本能给的：
#   ① 发出 o 到端口消失的耗时（确认真的进了深睡，不是假睡）
#   ② 按键后 USB 端口重现的耗时（含人手反应 + USB 枚举，仅供记录，不能当 300 ms 判据）
#   ③ 唤醒后的启动横幅与 center 标定行（顺带证明 NVS 标定没丢，M21 用得上）
#
# 本脚本给不了的：真正的"按键→可用"毫秒数。
#   原因：原生 USB 在深睡时断电，唤醒后要重新枚举，枚举完成前的串口数据会被丢掉，
#   所以抓到的第一帧时间戳必然 ≥ 枚举耗时（~1 s），只能当上界。
#   300 ms 这一项要用手机慢动作（240 fps）拍 OLED 点亮，见配套步骤。

param(
    [string]$Port = '',
    [int]$ReadSeconds = 8,
    [int]$SleepTimeoutSec = 25,
    [int]$WakeTimeoutSec = 120
)

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

$BlackList = @('COM14')   # CH343：只能烧录，看不到日志

function Say([string]$msg, [string]$color = 'Gray', [switch]$NoNL) {
    if ($NoNL) { Write-Host $msg -ForegroundColor $color -NoNewline }
    else       { Write-Host $msg -ForegroundColor $color }
}
function Ports { @([System.IO.Ports.SerialPort]::GetPortNames() | Sort-Object) }

function NewPort([string]$name) {
    $sp = New-Object System.IO.Ports.SerialPort
    $sp.PortName = $name
    $sp.BaudRate = 115200
    $sp.Parity    = [System.IO.Ports.Parity]::None
    $sp.DataBits  = 8
    $sp.StopBits  = [System.IO.Ports.StopBits]::One
    $sp.ReadTimeout  = 300
    $sp.WriteTimeout = 1000
    # 关键：DTR/RTS 都不能拉高，否则芯片会被当成复位时序送进下载模式
    $sp.DtrEnable = $false
    $sp.RtsEnable = $false
    return $sp
}

# ---------- 1. 选口 ----------
$availBefore = Ports
if ($availBefore.Count -eq 0) {
    Say '[失败] 现在一个串口都没有。请把板子的【原生 USB / OTG 口】插到电脑上（不是 COM 口那个 Type-C）。' Red
    exit 1
}
Say ("当前串口: " + ($availBefore -join ', ')) Gray

if (-not $Port) {
    $cand = @($availBefore | Where-Object { $BlackList -notcontains $_ })
    if ($cand.Count -eq 1) {
        $Port = $cand[0]
    } elseif ($cand.Count -gt 1) {
        Say ("[提示] 有多个候选口: " + ($cand -join ', ') + "，用 -Port 指定其中一个。") Yellow
        exit 1
    } else {
        Say '[失败] 只剩 CH343 的 COM14。日志要走原生 USB 口，请换插另一个 Type-C。' Red
        exit 1
    }
}
Say ("使用串口: $Port") Cyan

$logDir = 'D:\DWGC\_t'
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }
$logPath = Join-Path $logDir ("m28_wake_" + (Get-Date -Format 'yyyyMMdd-HHmmss') + ".log")

function AddLine([string]$t) { Add-Content -LiteralPath $logPath -Value $t -Encoding UTF8 }
AddLine ("# M28 sleep/wake  start=" + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + "  port=$Port")

# ---------- 2. 进深睡 ----------
Say ''
Say '=== 第 1 步：让板子进深睡 ===' Cyan
$sp = NewPort $Port
$sp.Open()
Start-Sleep -Milliseconds 300
try { $sp.DiscardInBuffer(); $sp.DiscardOutBuffer() } catch { }

$sp.Write("`r`n")
Start-Sleep -Milliseconds 250
$probe = ''
try { $probe = $sp.ReadExisting() } catch { }
if ($probe) { Say ("  命令通道有回显（" + $probe.Length + " 字节），正常") Gray }
else        { Say '  没有回显：确认这个口是原生 USB 口，且没被别的串口工具占着。' Yellow }

Say '  发命令 o ...' Gray
$tCmd = Get-Date
$sp.Write("o`r`n")

$vanished = $false
$deadline = (Get-Date).AddSeconds($SleepTimeoutSec)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 300
    if ((Ports) -notcontains $Port) { $vanished = $true; break }
}
try { if ($sp.IsOpen) { $sp.Close() } } catch { }

if (-not $vanished) {
    Say ("  [失败] $SleepTimeoutSec 秒内端口没消失，没进深睡。") Red
    Say '  排查：① 命令要发到原生 USB 口；② 横幅里 idle=1；③ 串口没被别的程序占着。' Yellow
    AddLine '# RESULT: FAIL  port did not vanish'
    exit 1
}
$sleepSec = [math]::Round(((Get-Date) - $tCmd).TotalSeconds, 2)
Say ("  已进深睡：发出命令后 $sleepSec s 端口消失") Green
AddLine ("# sleep_entry_s=" + $sleepSec)

# ---------- 3. 按键唤醒 ----------
Say ''
Say '=== 第 2 步：按 A 键唤醒 ===' Cyan
Say ("  脚本最多等 $WakeTimeoutSec s。现在按一下 A 键（GPIO18）。") Yellow

$tPrompt = Get-Date
$back    = $false
$portNow = $Port
$deadline = (Get-Date).AddSeconds($WakeTimeoutSec)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 120
    $now = Ports
    if ($now -contains $Port) { $back = $true; break }
    $newOnes = @($now | Where-Object { $availBefore -notcontains $_ })
    if ($newOnes.Count -gt 0) { $back = $true; $portNow = $newOnes[0]; break }
}
if (-not $back) {
    Say ("  [失败] $WakeTimeoutSec 秒内端口没回来。") Red
    AddLine '# RESULT: FAIL  port did not come back'
    exit 1
}
$enumMs = [math]::Round(((Get-Date) - $tPrompt).TotalMilliseconds, 0)
Say ("  端口重现：从提示起算 $enumMs ms（含你的反应时间与 USB 枚举，这一项不算判据）") Green
AddLine ("# usb_reenum_ms=" + $enumMs + "  port=" + $portNow)
if ($enumMs -gt 20000) {
    Say '  [注意] 这么久才回来，很可能是 600 s 兜底定时唤醒，不是你按的键。' Yellow
}

# ---------- 4. 抓横幅 ----------
Say ''
Say '=== 第 3 步：抓启动横幅与标定行 ===' Cyan
$sp2 = $null; $opened = $false
for ($i = 0; $i -lt 40; $i++) {
    try { $sp2 = NewPort $portNow; $sp2.Open(); $opened = $true; break }
    catch { Start-Sleep -Milliseconds 200 }
}
if (-not $opened) {
    Say '  [失败] 端口回来了但打不开（被占用？）' Red
    AddLine '# RESULT: FAIL  cannot open after wake'
    exit 1
}

$buf = ''; $tEnd = (Get-Date).AddSeconds($ReadSeconds)
$gotBanner = $false; $gotCenter = $false; $firstTus = $null
while ((Get-Date) -lt $tEnd) {
    try { $chunk = $sp2.ReadExisting() } catch { $chunk = '' }
    if ($chunk) {
        $buf += $chunk
        while ($buf.Contains("`n")) {
            $i2 = $buf.IndexOf("`n")
            $line = $buf.Substring(0, $i2).TrimEnd("`r")
            $buf = $buf.Substring($i2 + 1)
            if ($line.Length -eq 0) { continue }
            AddLine $line
            if ($line -like '# DWGC joystick*') { $gotBanner = $true; Say ("  " + $line) White }
            if ($line -like '# center*')       { $gotCenter = $true; Say ("  " + $line) White }
            if ($null -eq $firstTus -and $line -match '^(\d+),') { $firstTus = [double]$matches[1] }
        }
    } else { Start-Sleep -Milliseconds 20 }
    if ($gotBanner -and $gotCenter) { break }
}
try { if ($sp2.IsOpen) { $sp2.Close() } } catch { }

# ---------- 5. 汇总 ----------
Say ''
Say '================ 汇总 ================' Cyan
Say ("进睡：命令→端口消失 $sleepSec s") White
Say ("唤醒：提示→端口重现 $enumMs ms（含 USB 枚举，非判据）") White
if (-not $gotBanner) { Say '没抓到横幅：串口打开太晚，数据已被丢掉（正常现象，不影响结论）' Yellow }
if (-not $gotCenter) { Say '没抓到 center 行：同上' Yellow }
if ($null -ne $firstTus) {
    Say ("首帧 t_us=" + [math]::Round($firstTus/1000.0,1) + " ms —— 只能当上界，别写进台账") Yellow
}
Say ''
Say '300 ms 判据要走手机慢动作，见配套步骤。' Cyan
Say ("原始日志: $logPath") Gray