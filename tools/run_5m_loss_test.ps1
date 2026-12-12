<#
  DWGC 5 m 丢包测试  ——  对应 docs\测试手册.md 的 T1 / 指标 M14（≤0.5%）
  ============================================================================
  v2（2026-12-11 晚）：针对首次实跑暴露的两个缺陷加了保护
    · 中途停发看门狗：连续 SilenceAbort 秒没有新帧就立刻收尾并判"本轮作废"，
      不再像第一次那样白等 400 秒、把"脚本跑了 600 s"误当成"连续 10 min"。
    · 进度行改成增量计数（原写法恒为 0），并同时报"脚本时长"与"数据跨度"。
    · 摘要里明确标"有效/作废"，避免把截断的数据当 M14 用。

  双击同目录的 run_5m_loss_test.bat 运行；手动传参：
      pwsh -File run_5m_loss_test.ps1 -Seconds 600

  电脑侧只做四件事：
    1) 切到板子热点 DWGC-AP，确认拿到 192.168.4.2（固件是单播，不是广播）
    2) 后台跑 tools\udp_recv.py 落 CSV（它每收到心跳就回 ack，固件才按 100 Hz 发）
    3) 每 10 s 记一条 RSSI / 信道 / 速率；5 m 处没有串口，这是唯一现场证据
    4) 收尾时算丢包率、平均帧率、最长静默，写一份 summary

  板子那边（脚本管不了）：
    · 摇杆或按键要一直"出死区/按住"（阈值 ACTIVITY_MIN=16，满量程 0.8% 就够），
      否则 30 s 进待机、停上报 —— 首次实跑就是栽在这里。
    · 5V 适配器供电，板子放到 5 m 外。
#>

param(
    [int]    $Seconds       = 600,          # 单轮时长（秒），M14 要求连续 10 min
    [string] $Ssid          = 'DWGC-AP',    # 板子热点名（config.h 的 WIFI_SSID）
    [string] $Gateway       = '192.168.4.1',
    [string] $HostIp        = '192.168.4.2',# 固件 HOST_IP：板子只往这个地址单播
    [int]    $WarmupSeconds = 15,           # 起跑前等第一帧的宽限
    [int]    $SilenceAbort  = 30,           # 中途连续这么久没新帧就判"板子停发"
    [switch] $SelfTest                      # 合成数据验证统计逻辑，不碰网络
)

$ErrorActionPreference = 'Stop'
# 控制台按 UTF-8 输出，避免中文变乱码（配合 .ps1 的 UTF-8 BOM）
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$root = 'D:\DWGC'
$tDir = Join-Path $root '_t'
if (-not (Test-Path -LiteralPath $tDir)) { New-Item -ItemType Directory -Path $tDir | Out-Null }

function Say([string]$msg, [string]$color = 'Gray') { Write-Host $msg -ForegroundColor $color }

# ============================================================================
# 统计核心：只认 CSV，与收包过程解耦，便于 -SelfTest 单独验证
#   列：t_ms, seq, x, y, x2, y2, trig, buttons, vbat, lost, t_mono_ms
#   间隔计算一律用 t_mono_ms（单调时钟）
# ============================================================================
function Get-RunStats {
    param([string]$Path)

    $total = 0L; $lost = 0L
    $firstMono = $null; $lastMono = $null; $prevMono = $null
    $maxGap = 0.0; $gapAtMs = 0.0

    $sr = [System.IO.StreamReader]::new($Path)
    try {
        [void]$sr.ReadLine()
        while ($null -ne ($line = $sr.ReadLine())) {
            if ($line.Length -eq 0) { continue }
            $f = $line.Split(',')
            if ($f.Length -lt 11) { continue }

            $total++
            $lost = [long]$f[9]
            $m = [double]$f[10]

            if ($null -eq $firstMono) { $firstMono = $m }
            if ($null -ne $prevMono) {
                $gap = $m - $prevMono
                if ($gap -gt $maxGap) { $maxGap = $gap; $gapAtMs = $m - $firstMono }
            }
            $prevMono = $m
            $lastMono = $m
        }
    }
    finally { $sr.Close() }

    $durS = if ($null -ne $firstMono -and $null -ne $lastMono) {
        [Math]::Max(0.001, ($lastMono - $firstMono) / 1000.0)
    } else { 0 }
    $fps  = if ($durS -gt 0) { $total / $durS } else { 0 }
    $rate = 100.0 * $lost / [Math]::Max(1, ($total + $lost))

    [pscustomobject]@{
        Rows   = $total
        Lost   = $lost
        DurS   = [Math]::Round($durS, 2)
        Fps    = [Math]::Round($fps, 1)
        Rate   = [Math]::Round($rate, 3)
        MaxGap = [Math]::Round($maxGap, 0)
        GapAt  = [Math]::Round($gapAtMs, 0)
        Pass   = ($rate -le 0.5)
    }
}

# 增量数 CSV 行数：只读上次读过之后的字节，不受文件变大影响
function Update-RowCount {
    param([string]$Path, [ref]$Pos, [ref]$Count)
    if (-not (Test-Path -LiteralPath $Path)) { return }
    $fs = $null
    try {
        $fs = [System.IO.FileStream]::new($Path, [System.IO.FileMode]::Open,
                                          [System.IO.FileAccess]::Read,
                                          [System.IO.FileShare]::ReadWrite)
        if ($fs.Length -le $Pos.Value) { return }
        $fs.Seek($Pos.Value, [System.IO.SeekOrigin]::Begin) | Out-Null
        $buf = New-Object byte[] 65536
        $skipHeader = ($Pos.Value -eq 0)
        while (($read = $fs.Read($buf, 0, $buf.Length)) -gt 0) {
            for ($i = 0; $i -lt $read; $i++) {
                if ($buf[$i] -eq 10) {
                    if ($skipHeader) { $skipHeader = $false } else { $Count.Value++ }
                }
            }
        }
        $Pos.Value = $fs.Position
    }
    catch { }
    finally { if ($fs) { $fs.Dispose() } }
}

# ============================================================================
# -SelfTest：合成已知答案的数据，验证统计与判定
# ============================================================================
if ($SelfTest) {
    Say ''
    Say '  自检模式：合成数据验证统计逻辑，不联网、不碰板子' Cyan
    $tmp = Join-Path $env:TEMP 'dwgc_selftest.csv'
    $n = 60000; $inject = 200; $rows = $n + $inject
    $sw = [System.IO.StreamWriter]::new($tmp, $false, [System.Text.Encoding]::UTF8)
    try {
        $sw.WriteLine('t_ms,seq,x,y,x2,y2,trig,buttons,vbat,lost,t_mono_ms')
        $seq = 0; $lostAcc = 0; $mono = 0.0
        for ($i = 0; $i -lt $rows; $i++) {
            if ($i -eq 30000) { $mono += 120.0; $lostAcc = $inject }
            $sw.WriteLine(("0,{0},0,0,0,0,0,0,3.2,{1},{2:F3}" -f ($seq -band 0xFFFF), $lostAcc, $mono))
            $mono += 10.0
            $seq++
        }
    }
    finally { $sw.Close() }

    $s = Get-RunStats -Path $tmp
    $expRate = 100.0 * $inject / $rows
    $expGap = 130          # 120 ms 断流叠在 10 ms 正常间隔上
    Say ("  收包 {0}   丢包 {1}   丢包率 {2:F3}%（应为 {3:F3}%）" -f $s.Rows, $s.Lost, $s.Rate, $expRate)
    Say ("  数据跨度 {0} s   帧率 {1} fps   最长静默 {2} ms（应为 {3}）" -f $s.DurS, $s.Fps, $s.MaxGap, $expGap)

    # 顺便验一次增量行数：从头读一遍应得 rows
    $pos = 0; $cnt = 0
    Update-RowCount -Path $tmp -Pos ([ref]$pos) -Count ([ref]$cnt)
    Say ("  增量计数 {0} 行（应为 {1}）" -f $cnt, $rows)

    $ok = ($s.Rows -eq $rows) -and ($s.Lost -eq $inject) -and
          ([Math]::Abs($s.Rate - $expRate) -lt 0.01) -and
          ([Math]::Abs($s.MaxGap - $expGap) -lt 1) -and
          ($cnt -eq $rows) -and ($s.Pass -eq $true)
    if ($ok) { Say '  自检通过' Green } else { Say '  自检失败' Red }
    Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue
    exit $(if ($ok) { 0 } else { 1 })
}

# ============================================================================
# 正式流程
# ============================================================================
Say ''
Say '==================================================================' Cyan
Say '  DWGC 5 m 丢包测试（M14：≤0.5%，同房间连续 10 min）' Cyan
Say '==================================================================' Cyan
Say ''
Say '  开跑前请确认板子那边已经做了这三件：' Yellow
Say '    1) 摇杆推偏并固定住，或按住某个按键（任一轴 ≥16 就算"有动作"）'
Say '    2) 串口线已拔掉、改用 5V 适配器供电'
Say '    3) 板子已放到 5 m 外，与本机之间无金属遮挡'
Say ''

# ---- 选文件编号 ----
$stamp = Get-Date -Format 'yyyyMMdd'
$existing = Get-ChildItem -LiteralPath $tDir -Filter '*5m-M14_run*.csv' -ErrorAction SilentlyContinue
$runNo = 1
if ($existing) {
    $nums = $existing | ForEach-Object { if ($_.BaseName -match '_run(\d+)$') { [int]$Matches[1] } }
    if ($nums) { $runNo = (($nums | Measure-Object -Maximum).Maximum) + 1 }
}
$tag      = "$stamp-5m-M14_run$runNo"
$csvPath  = Join-Path $tDir "$tag.csv"
$conPath  = Join-Path $tDir "${tag}_console.txt"
$wlanPath = Join-Path $tDir "wlan_5m_run$runNo.log"
$sumPath  = Join-Path $tDir "${tag}_summary.txt"
Say "  本轮文件名：$tag" Green
Say ''

# ---- 切 Wi-Fi ----
$prevSsid = (netsh wlan show interfaces | Select-String -Pattern '^\s*SSID\s+:\s*(.+)$' |
             Select-Object -First 1).Matches.Groups[1].Value
if ($prevSsid) { $prevSsid = $prevSsid.Trim() }
Say "  当前无线：$(if($prevSsid){$prevSsid}else{'（未连接）'})"

function Get-WlanIp {
    (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
     Where-Object { $_.InterfaceAlias -like 'WLAN*' -and $_.IPAddress -like '192.168.4.*' } |
     Select-Object -First 1).IPAddress
}

$ip = Get-WlanIp
if (-not $ip) {
    $profiles = (netsh wlan show profiles) -join "`n"
    if ($profiles -notmatch [regex]::Escape($Ssid)) {
        Say ''
        Say "  [失败] 本机没有保存过热点 $Ssid 的配置，脚本连不了。" Red
        Say "    先手动连一次：右下角无线列表 → $Ssid → 密码 dwgc1234 → 勾选自动连接。"
        exit 1
    }
    Say "  正在连接 $Ssid ..." Yellow
    netsh wlan connect name="$Ssid" ssid="$Ssid" | Out-Null
    $deadline = (Get-Date).AddSeconds(20)
    while ((Get-Date) -lt $deadline -and -not $ip) {
        Start-Sleep -Milliseconds 800
        $ip = Get-WlanIp
    }
}

if (-not $ip) {
    Say ''
    Say '  [失败] 没能拿到 192.168.4.x 地址，本轮不开始。' Red
    $ping = $false
    try { $ping = (New-Object System.Net.NetworkInformation.Ping).Send($Gateway, 1000).Status -eq 'Success' } catch { }
    Say "    网关 $Gateway 可达：$(if($ping){'是'}else{'否'})"
    $scan = netsh wlan show networks | Out-String
    if ($scan -match [regex]::Escape($Ssid)) {
        Say "    扫描能看到 $Ssid：是 —— 热点在广播，问题在密码或握手。" Yellow
        Say '    核对 config.h：密码 dwgc1234、WPA2-Personal。'
    } else {
        Say "    扫描能看到 $Ssid：否 —— 板子没发信标。" Yellow
        Say '    处理顺序：串口发 w 重试 → 冷复位 → 仍不行才考虑擦 NVS（会丢标定）。' Yellow
    }
    exit 1
}
Say "  已连上 $Ssid，本机 IP = $ip   OK" Green

if ($ip -ne $HostIp) {
    Say ''
    Say "  [严重警告] 本机 IP 是 $ip，而板子只往 $HostIp 单播。" Red
    Say '    现在开跑必然是 0 帧。让本机重新拿 .2：断开热点重连，或踢掉占号的其它设备。' Yellow
    Say ''
}

# ---- 找 python ----
$py = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
if (-not $py) {
    $cand = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
    if (Test-Path -LiteralPath $cand) { $py = $cand }
}
if (-not $py) { Say '  [失败] 找不到 python.exe。' Red; exit 1 }

# ---- 起收包 ----
$env:PYTHONIOENCODING = 'utf-8'
$pyArgs = @('-X', 'utf8', '-u', (Join-Path $root 'tools\udp_recv.py'), $csvPath)
Say "  启动 udp_recv.py → $csvPath"
$proc = Start-Process -FilePath $py -ArgumentList $pyArgs -RedirectStandardOutput $conPath -NoNewWindow -PassThru
Start-Sleep -Milliseconds 800
if ($proc.HasExited) { Say "  [失败] udp_recv.py 已退出，看 $conPath" Red; exit 1 }

# ---- 预热 ----
Say "  等待第一帧（最多 $WarmupSeconds s）..." Gray
$gotFrame = $false
$pos = 0; $rowCount = 0
$warmDeadline = (Get-Date).AddSeconds($WarmupSeconds)
while ((Get-Date) -lt $warmDeadline) {
    Start-Sleep -Milliseconds 400
    Update-RowCount -Path $csvPath -Pos ([ref]$pos) -Count ([ref]$rowCount)
    if ($rowCount -gt 0) { $gotFrame = $true; break }
}
if (-not $gotFrame) {
    if ($proc -and -not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Milliseconds 400
    Say ''
    Say '  [失败] ' -NoNewline; Say "$WarmupSeconds 秒内一帧都没收到，本轮不开始。" Red
    Say '  按可能性排查：' Yellow
    if ($ip -ne $HostIp) { Say "    0) 本机 IP=$ip，固件 HOST_IP=$HostIp，板子没发给你。" Red }
    Say '    1) 板子在待机 —— 适配器供电会重启，待机会自己变回开，30 s 不动就停上报。'
    Say '    2) 板子没上电 / 适配器没插好 —— 看板载灯是否在呼吸。'
    Say '    3) 防火墙拦了 UDP 4210 入站，python.exe 需要放行。'
    exit 1
}
Say '  收到第一帧，链路通' Green

# ---- 计时 + 看门狗 + 采 WLAN ----
Add-Content -LiteralPath $wlanPath -Value (
    "[{0}] START ip={1} ssid={2}  {3}" -f (Get-Date -Format 'HH:mm:ss'), $ip, $Ssid,
    ((netsh wlan show interfaces | Select-String -Pattern 'SSID|Rssi|Channel|Signal|Receive rate|信号|信道|接收速率') -join ' | '))

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$next = 10
$leftAp = $false
$stalled = $false
$lastGrow = Get-Date
$lastCount = $rowCount
Say ''
Say "  开始计时 $Seconds s（连续 $SilenceAbort s 无新帧会自动收尾）" Cyan

try {
    while ($sw.Elapsed.TotalSeconds -lt $Seconds) {
        Start-Sleep -Milliseconds 500
        Update-RowCount -Path $csvPath -Pos ([ref]$pos) -Count ([ref]$rowCount)
        if ($rowCount -gt $lastCount) { $lastCount = $rowCount; $lastGrow = Get-Date }

        # 看门狗：板子停发（待机/掉电/压杆松了）就不再空等
        if (((Get-Date) - $lastGrow).TotalSeconds -ge $SilenceAbort) {
            Say ''
            Say "  [中断] 已连续 $SilenceAbort s 没有新帧，板子停发了，本轮判作废。" Red
            Say '         最可能：压杆/压键松了，30 s 无操作进待机；其次适配器掉了。' Yellow
            $stalled = $true
            break
        }

        if ($sw.Elapsed.TotalSeconds -ge $next) {
            $curIp = Get-WlanIp
            $w = (netsh wlan show interfaces | Select-String -Pattern 'Rssi|Channel|Signal|Receive rate|信号|信道|接收速率' |
                  ForEach-Object { $_.ToString().Trim() }) -join ' | '
            Say ("  [{0}] {1,3}s  收包 {2,6}  本机IP {3}" -f
                 (Get-Date -Format 'HH:mm:ss'), $next, $rowCount, $(if($curIp){$curIp}else{'—'}))
            Add-Content -LiteralPath $wlanPath -Value (
                "[{0}] {1,3}s rows={2} ip={3} {4}" -f (Get-Date -Format 'HH:mm:ss'), $next, $rowCount,
                $(if($curIp){$curIp}else{'none'}), $w)
            if (-not $leftAp -and -not $curIp) {
                Say '  [警告] 中途掉出 DWGC-AP！本轮不能当连续 10 min。' Red
                $leftAp = $true
            }
            $next += 10
        }
    }
}
finally {
    Start-Sleep -Milliseconds 2500      # 等 udp_recv 的一个 flush 周期
    if ($proc -and -not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Milliseconds 500
}

# ---- 算结果 ----
Say ''
Say '  统计中...' Gray
$s = Get-RunStats -Path $csvPath

# RSSI 统计：5 m 处唯一能判断"这轮环境有没有被扰动"的现场证据
$rssi = @()
if (Test-Path -LiteralPath $wlanPath) {
    foreach ($ln in [System.IO.File]::ReadLines($wlanPath)) {
        $mm = [regex]::Match($ln, 'Rssi\s*:\s*(-?\d+)')
        if ($mm.Success) { $rssi += [int]$mm.Groups[1].Value }
    }
}
$rAvg = if ($rssi.Count) { [Math]::Round(($rssi | Measure-Object -Average).Average, 0) } else { $null }
$rMin = if ($rssi.Count) { ($rssi | Measure-Object -Minimum).Minimum } else { $null }
$rMax = if ($rssi.Count) { ($rssi | Measure-Object -Maximum).Maximum } else { $null }
$rSpread = if ($null -ne $rAvg) { $rMax - $rMin } else { 0 }

$valid = (-not $stalled) -and (-not $leftAp) -and ($s.DurS -ge ($Seconds * 0.9))
$verdict = if ($s.Pass) { '达标（≤0.5%）' } else { '不达标（>0.5%）' }
$color   = if ($valid -and $s.Pass) { 'Green' } else { 'Red' }

Say ''
Say '  ---------------- 本轮结果 ----------------' Cyan
Say ("  收包 {0:N0}   丢包 {1:N0}   丢包率 {2:F2}%   → M14 {3}" -f $s.Rows, $s.Lost, $s.Rate, $verdict) $color
Say ("  数据跨度 {0:F1} s（脚本跑了 {1:F0} s）   平均 {2:F1} fps   最长静默 {3:F0} ms" -f
     $s.DurS, $sw.Elapsed.TotalSeconds, $s.Fps, $s.MaxGap)
if ($null -ne $rAvg) {
    $rc = if ($rSpread -le 3) { 'Green' } else { 'Yellow' }
    Say ("  RSSI 均值 {0} dBm（{1}…{2}，摆幅 {3} dB）" -f $rAvg, $rMin, $rMax, $rSpread) $rc
    if ($rSpread -gt 4) { Say '  RSSI 摆幅 >4 dB：这轮环境被扰动过（有人走动/遮挡/手挡天线），建议重跑' Yellow }
}
if (-not $valid) {
    Say '  本轮判定：作废，不能当 M14 数据用。' Red
    if ($stalled)  { Say "    · 板子中途停发（数据只到 $($s.DurS) s）" }
    if ($leftAp)   { Say '    · 中途掉出热点' }
    if ($s.DurS -lt ($Seconds * 0.9)) { Say ("    · 数据跨度 {0:F0} s 不足 {1} s" -f $s.DurS, $Seconds) }
} else {
    Say '  本轮判定：有效' Green
}
if ($valid -and $s.Fps -lt 50) {
    Say ("  注意：平均帧率只有 {0:F1} fps，丢包率 {1:F1}% 已远超距离能解释的范围，" -f $s.Fps, $s.Rate) Yellow
    Say '        先查电脑 Wi-Fi 省电模式与信道干扰，别直接写进报告。' Yellow
}
Say '  -----------------------------------------' Cyan
Say ''
Say "  CSV     : $csvPath"
Say "  控制台   : $conPath"
Say "  WLAN    : $wlanPath"
Say "  摘要     : $sumPath"
Say ''

# ---- 写摘要 ----
$sum = @(
    'DWGC 5 m 丢包测试（M14：≤0.5%）'
    "时间      : $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
    "工况      : 5 m 同房间 / 脚本 $([Math]::Round($sw.Elapsed.TotalSeconds,0)) s / 有效数据 $($s.DurS) s / 适配器供电"
    "热点      : $Ssid   本机 IP $ip"
    "收包      : $($s.Rows)"
    "丢包      : $($s.Lost)"
    ("丢包率    : {0:F2}%   → {1}" -f $s.Rate, $verdict)
    ("平均帧率  : {0:F1} fps" -f $s.Fps)
    ("最长静默  : {0:F0} ms" -f $s.MaxGap)
    ("RSSI      : {0} dBm（{1}…{2}，摆幅 {3} dB）" -f $rAvg, $rMin, $rMax, $rSpread)
    ("有效性    : {0}" -f $(if($valid){'有效'}else{'作废（未跑满/中途停发/掉线）'}))
    ("停发      : {0}" -f $(if($stalled){'是'}else{'否'}))
    "CSV       : $csvPath"
    'WLAN 日志 : ' + $wlanPath
) -join "`r`n"
Set-Content -LiteralPath $sumPath -Value $sum -Encoding utf8

# ---- 还原 Wi-Fi ----
if ($prevSsid -and $prevSsid -ne $Ssid) {
    Say ''
    Say "  正在切回原来的网络 $prevSsid ..." Gray
    netsh wlan connect name="$prevSsid" | Out-Null
    Start-Sleep -Seconds 3
    $back = (netsh wlan show interfaces | Select-String -Pattern '^\s*SSID\s+:\s*(.+)$' |
             Select-Object -First 1).Matches.Groups[1].Value
    if ($back) { Say "  已回到 $($back.Trim())（校园网可能要重新认证）" Green }
}
Say ''
