<#
  DWGC M12/M13 延迟采集（1 m 桌面，固件 v0.9.16）
  ==========================================================================
  判据：M12  P50 ≤15 ms、P95 ≤22 ms、max ≤35 ms
        M13  σ ≤4 ms、峰峰 ≤20 ms
        口径：摇杆动作 → 上位机可显示；本项目用 心跳往返 RTT/2 估计。

  它做四件事：
    1) 连 DWGC-AP，确认本机拿到 192.168.4.2（板子单播，地址不对就一包不收）
    2) 起 DWGC_Host.exe —— 它每收到一个心跳就回 2 字节 ack，固件才有 RTT 样本
    3) 打开原生 USB 串口，发 q（关 CSV，减主循环占用）、l（开逐包 rtt 明细），
       把日志写进 _t\serial_1m_rtt_<时间>.log
    4) 收工后自动跑 tools\rtt_stats.py 出 P50/P95/σ/峰峰 与直方图

  用法（本机没装 PowerShell 7，用 5.1 跑；双击 run_m12_m13_rtt.bat 最省事）：
      powershell -NoProfile -ExecutionPolicy Bypass -File D:\DWGC\tools\run_m12_m13_rtt.ps1
      ... -Minutes 5         前一半静置、后一半推杆（默认 10 分钟 = 5+5）
      ... -CheckOnly         只看环境，不采集
      ... -Port COM16        跳过自动找口，手动指定

  采集前请确认：板子插在【原生 USB 口】（VID_303A&PID_1001），
  并用胶带按住 C 键 —— 否则 30 s 无动作进待机，数据流断掉。
#>

param(
    [string] $Port     = '',                       # 留空 = 自动按 VID_303A&PID_1001 找
    [int]    $Minutes  = 10,
    [string] $Ssid     = 'DWGC-AP',
    [string] $HostIp   = '192.168.4.2',
    [string] $HostExe  = 'D:\DWGC\host\DWGC_Host\build\DWGC_Host.exe',
    [string] $QtBin    = '',                       # 留空 = 从 CMakeCache / D:\QT 自动找 mingw_64\bin
    [int]    $Warmup   = 15,                       # 预热丢弃秒数（关联/上位机启动的瞬态不计入统计）
    [switch] $NoHost,                              # 上位机已手动开着时用
    [switch] $CheckOnly                            # 只检查环境
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$root  = 'D:\DWGC'
$tDir  = Join-Path $root '_t'
if (-not (Test-Path -LiteralPath $tDir)) { New-Item -ItemType Directory -Path $tDir | Out-Null }
$stamp = Get-Date -Format 'yyyyMMdd_HHmm'
$log   = Join-Path $tDir "serial_1m_rtt_$stamp.log"

function Say([string]$m, [string]$c = 'Gray') { Write-Host $m -ForegroundColor $c }

# ---------------------------------------------------------------- 找板子的原生 USB 串口
function Find-BoardPort {
    # 注意：板子的原生 USB 是【复合设备】，一个 VID_303A&PID_1001 下面挂着两个接口：
    #   MI_00 → HID 手柄   MI_01 → CDC 串口(COMx)
    # 所以不能只取第一条命中的设备，必须挑"名字里带 (COMx)"的那一条。
    # 还必须排除"幽灵设备"：拔插/重枚举后 PnP 表里会留一条已不在位的旧记录（Status 非 OK），
    # 名字里可能还带着一个早已不存在的 COM 号。
    $live = @([System.IO.Ports.SerialPort]::GetPortNames())     # 只有真正可用的口才在这里
    $devs = @(Get-CimInstance Win32_PnPEntity -ErrorAction SilentlyContinue |
              Where-Object { $_.DeviceID -match 'VID_303A' -and $_.Status -eq 'OK' })
    foreach ($d in $devs) {
        $m = [regex]::Match([string]$d.Name, '\(COM(\d+)\)')
        if ($m.Success) {
            $p = "COM$($m.Groups[1].Value)"
            if ($live -contains $p) { return $p }
        }
    }
    # 兜底：拿现有 COM 口名去反查 PnP 关联
    foreach ($p in $live) {
        $hit = $devs | Where-Object { $_.Name -match [regex]::Escape("($p)") } | Select-Object -First 1
        if ($hit) { return $p }
    }
    return $null
}

# ---------------------------------------------------------------- 热点与 IP
function Get-WlanIp {
    (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
     Where-Object { $_.InterfaceAlias -like 'WLAN*' -and $_.IPAddress -like '192.168.4.*' } |
     Select-Object -First 1).IPAddress
}

# ---------------------------------------------------------------- Qt 运行库
# 本机 PATH 里有 D:\Tools\Wireshark\Qt6Core.dll，会被 Windows 优先加载，
# 使 DWGC_Host.exe 抛 0xC0000139（找不到入口点）。所以启动前把 Qt 自己的 bin 放到 PATH 最前面。
function Get-QtBin {
    if ($QtBin -and (Test-Path -LiteralPath (Join-Path $QtBin 'Qt6Core.dll'))) { return $QtBin }
    $cands = @()
    $cache = Join-Path (Split-Path $HostExe -Parent) 'CMakeCache.txt'
    if (Test-Path -LiteralPath $cache) {
        $hit = Select-String -LiteralPath $cache -Pattern '^Qt6Core_DIR:PATH=(.+)$' | Select-Object -First 1
        if ($hit) {
            $d = $hit.Matches[0].Groups[1].Value.Trim()          # ...\mingw_64\lib\cmake\Qt6Core
            $prefix = Split-Path (Split-Path (Split-Path $d -Parent) -Parent) -Parent
            $cands += (Join-Path $prefix 'bin')
        }
    }
    foreach ($root in @('D:\QT', 'D:\Qt', 'C:\Qt', 'E:\QT', 'E:\Qt')) {
        if (-not (Test-Path -LiteralPath $root)) { continue }
        Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -match '^\d+\.\d+' } | ForEach-Object {
                $cands += (Join-Path $_.FullName 'mingw_64\bin')
                $cands += (Join-Path $_.FullName 'msvc2022_64\bin')
            }
    }
    foreach ($c in $cands) {
        if ($c -and (Test-Path -LiteralPath (Join-Path $c 'Qt6Core.dll'))) { return $c }
    }
    return $null
}

function Get-MingwBin {
    foreach ($root in @('D:\QT\Tools', 'D:\Qt\Tools', 'C:\Qt\Tools')) {
        if (-not (Test-Path -LiteralPath $root)) { continue }
        $d = Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue |
             Where-Object { $_.Name -like 'mingw*' } | Select-Object -First 1
        if ($d) { return (Join-Path $d.FullName 'bin') }
    }
    return $null
}

function Start-HostExe([string]$QtBin, [string]$MingwBin) {
    # 直接改 PATH 前缀后用 .NET 起进程（5.1 的 Start-Process 没有 -Environment）
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName         = $HostExe
    $psi.WorkingDirectory = (Split-Path $HostExe -Parent)
    $psi.UseShellExecute  = $false
    $old = [Environment]::GetEnvironmentVariable('PATH')
    $parts = @($QtBin, $MingwBin) + @($old -split ';') | Where-Object { $_ }
    $psi.EnvironmentVariables['PATH'] = ($parts -join ';')
    return [System.Diagnostics.Process]::Start($psi)
}

Say ''
Say '==================================================================' Cyan
Say '  DWGC M12/M13 延迟采集（1 m，RTT/2 口径）' Cyan
Say '==================================================================' Cyan
Say ''

# 1) 串口
if (-not $Port) { $Port = Find-BoardPort }
if (-not $Port) {
    Say '  [失败] 没找到板子的原生 USB 串口。' Red
    Say '    板子上有两个 USB-C：只有标 USB 的那个（原生口）才输出固件日志，' Yellow
    Say '    CH343（COM14）只能烧录。把线换到原生口再跑。' Yellow
    Say '' Gray
    Say '  ---- 现场情况（贴给我就能判断）----' Gray
    $ports = @([System.IO.Ports.SerialPort]::GetPortNames())
    Say ("    现有 COM 口 : " + $(if ($ports.Count) { $ports -join ', ' } else { '（一个都没有）' })) Gray
    $d3 = @(Get-CimInstance Win32_PnPEntity -ErrorAction SilentlyContinue |
            Where-Object { $_.DeviceID -match 'VID_303A' })
    if ($d3.Count) {
        foreach ($d in $d3) { Say ("    303A 设备  : " + $d.Status + " | " + $d.Name) Gray }
    } else {
        Say '    303A 设备  : （没有，说明板子没被识别或没上电）' Yellow
    }
    exit 1
}
Say "  串口      : $Port" Green

# 2) Wi-Fi
$ip = Get-WlanIp
if (-not $ip) {
    Say "  当前不在 $Ssid，正在连接..." Yellow
    # 刚跑完上一轮/网卡刚复位的头几秒，netsh 会连不上；重试三次，中间断一下再来。
    for ($k = 1; $k -le 3 -and -not $ip; $k++) {
        if ($k -gt 1) { netsh wlan disconnect | Out-Null; Start-Sleep -Seconds 2 }
        netsh wlan connect name="$Ssid" ssid="$Ssid" | Out-Null
        $deadline = (Get-Date).AddSeconds(15)
        while ((Get-Date) -lt $deadline -and -not $ip) {
            Start-Sleep -Milliseconds 800
            $ip = Get-WlanIp
        }
    }
}
if (-not $ip) {
    Say "  [失败] 没连上 $Ssid（或没拿到 192.168.4.x）。" Red
    Say '    处理顺序：scan 能否看到 DWGC-AP → 串口发 w 重试 → 板子重新上电 → 冷复位。' Yellow
    Say '    注意：只有扫得到 DWGC-AP 才连得上；扫不到说明板子不在跑 AP（可能停在下载模式）。' Yellow
    exit 1
}
Say "  本机 IP   : $ip（板子 HOST_IP = $HostIp）" $(if ($ip -eq $HostIp) { 'Green' } else { 'Red' })
if ($ip -ne $HostIp) {
    Say '  [严重] IP 不是 .2，板子不会把包发给你，采下去一定是 0 样本。' Red
    Say '         断开热点重连，直到拿到 192.168.4.2。' Red
    exit 1
}

# 3) 上位机
$hostProc = Get-Process DWGC_Host -ErrorAction SilentlyContinue
if ($NoHost) {
    # 不启动、也不检查 DWGC_Host —— 用来配 tools\udp_recv.py 这类外部 ack 响应端做 A/B
    Say '  上位机    : 跳过（-NoHost，假定已有 ack 响应端在跑）' Green
} else {
    if ($hostProc) { Stop-Process -Id $hostProc.Id -Force; Start-Sleep -Milliseconds 500 }
    if (-not (Test-Path -LiteralPath $HostExe)) { Say "  [失败] 找不到 $HostExe" Red; exit 1 }
    $qtBin = Get-QtBin
    $mgBin = Get-MingwBin
    if ($qtBin) {
        Say "  Qt 运行库 : $qtBin" Green
    } else {
        Say '  [警告] 没找到 Qt6 运行库（Qt6Core.dll）。' Yellow
        Say '    本机 PATH 里有 Wireshark 的 Qt6Core.dll，会被抢先加载，' Yellow
        Say '    导致 DWGC_Host 报 0xC0000139（找不到入口点）后秒退。' Yellow
    }
    Say '  上位机    : 启动 DWGC_Host.exe（它负责回 ack）' Green
    $hostProc = Start-HostExe -QtBin $qtBin -MingwBin $mgBin
    Start-Sleep -Seconds 3
    if ($hostProc.HasExited) {
        $ec = $hostProc.ExitCode
        Say ("  [失败] 上位机启动后立刻退出（ExitCode=$ec / 0x{0:X8}）" -f $ec) Red
        if ($ec -eq -1073741511) {
            Say '    0xC0000139 = DLL 入口点找不到，典型是加载了别的软件的 Qt6Core.dll。' Yellow
            Say '    确认 Qt 安装路径，或用 -QtBin 显式指定 ...\mingw_64\bin。' Yellow
        }
        exit 1
    }
}

$occupied = Get-NetUDPEndpoint -LocalPort 4210 -ErrorAction SilentlyContinue
if (-not $occupied) { Say '  [警告] 4210 端口没被占用，上位机可能没绑定成功。' Yellow }

if ($CheckOnly) {
    Say ''
    Say '  环境检查通过（-CheckOnly，未采集）' Green
    exit 0
}

# 4) 串口采集
Say ''
Say "  开始采集 $Minutes 分钟 → $log" Cyan
Say '  每 30 s 打一行进度；期间可以轻推杆，但别拔线、别让胶带松。' Gray
Say ''

$sp = $null
$lineCount = 0
$rttCount  = 0
$lastN     = 0
$halfLine  = 0            # 切到"推杆段"时的行号，用于事后分段统计
$phaseOn   = $false
$ackNow    = -1           # 板子累计收到的 ack 数（hz 行里的 ack=）
$ackChangeAt = Get-Date   # 上次 ack 计数变化的时刻
$ackWarned = $false
$sw = [System.IO.StreamWriter]::new($log, $false, [System.Text.Encoding]::UTF8)

try {
    $sp = New-Object System.IO.Ports.SerialPort($Port, 115200, 'None', 8, 'One')
    # 坑①：ESP32-S3 原生 USB 是 TinyUSB CDC，主机不拉 DTR 时固件一个字节都不发。
    # 坑②：但"DTR 在 Open 之前就是高"会被 USB-JTAG 当成复位时序，把板子送进下载模式
    #      （实测：连续几次开合后板上只剩"USB JTAG/serial debug unit"，HID 手柄消失）。
    # 正确顺序：两个线都先低 → Open → 300 ms 后再把 DTR 拉高。
    #      实测这样开合 3 次，数据正常、HID 一直在、端口号不变。
    $sp.RtsEnable = $false
    $sp.DtrEnable = $false
    $sp.ReadTimeout = 500
    $sp.Open()
    Start-Sleep -Milliseconds 300
    $sp.DtrEnable = $true
    Start-Sleep -Milliseconds 400
    $sp.DiscardInBuffer()

    # ---- 预检：3 s 内必须有字节，否则立刻停，不白等 10 分钟 ----
    $warm = ''
    $dl = (Get-Date).AddSeconds(3)
    while ((Get-Date) -lt $dl) { Start-Sleep -Milliseconds 200; $warm += $sp.ReadExisting() }
    if (-not $warm) {
        Say '  [失败] 串口打开了，但 3 s 内一个字节都没收到。' Red
        Say '    按顺序查：' Yellow
        Say '      1) 板子有没有上电、OLED 亮不亮；' Yellow
        Say '      2) COM 口是不是被别的程序占着（串口助手 / Arduino 串口监视器 / 上一个没退的窗口）；' Yellow
        Say '      3) 板子是不是进了待机（30 s 无动作）——用胶带按住 C 键；' Yellow
        Say '      4) 这根 USB 线是不是只能充电、不能传数据。' Yellow
        Say '    如果设备管理器里只剩 “USB JTAG/serial debug unit”、看不到 HID 手柄，' Yellow
        Say '    说明板子停在下载模式了，跑这一句复位（端口按实际改）：' Yellow
        Say ("      & `"{0}`" --port {1} --after hard_reset chip-id" -f
             'C:\Users\Admin\AppData\Local\Arduino15\packages\esp32\tools\esptool_py\5.3.0\esptool.exe', $Port) Yellow
        exit 1
    }
    Say ("  预检      : 串口有数据（{0} 字节）" -f $warm.Length) Green

    # ---- 命令：q 和 l 都是【切换】命令（固件里 csvOn = !csvOn / g_rttLog = !g_rttLog），
    #      盲发会"把本来关的打开"。必须看回显确认到目标状态，必要时再发一次。----
    $sp.DiscardInBuffer()
    $sp.Write("`r")
    Start-Sleep -Milliseconds 200

    $csvOff = $false
    for ($i = 0; $i -lt 3 -and -not $csvOff; $i++) {
        $sp.Write('q')
        Start-Sleep -Milliseconds 300
        $fb = $sp.ReadExisting()
        if ($fb -match 'csv=off') { $csvOff = $true; break }
        if ($fb -match 'csv=on') { continue }      # 刚才那下是打开，再发一次
    }
    if ($csvOff) {
        Say '  CSV 输出  : 已关闭（q → csv=off）' Green
    } else {
        Say '  [警告] 没能确认 CSV 已关。CSV 开着会往串口灌 50 行/秒，' Yellow
        Say '         挤占主循环，实测能把 max 从 33 ms 抬到 49 ms，这轮数据要打折扣。' Yellow
    }

    $rttOn = $false
    for ($i = 0; $i -lt 3 -and -not $rttOn; $i++) {
        $sp.Write('l')
        Start-Sleep -Milliseconds 450
        $fb = $sp.ReadExisting()
        if ($fb -match 'rttlog=on') { $rttOn = $true; break }
        if ($fb -match 'rttlog=off') { continue }   # 刚才那下是关，再发一次
        if (-not $fb) { continue }
    }
    if ($rttOn) {
        Say '  rtt 明细  : 已打开（每个 ack 打一行 # rtt=）' Green
    } else {
        Say '  [警告] 没能确认 rtt 明细已打开，这次可能只有 hz 行汇总、拿不到 P50/P95。' Yellow
        Say '         固件里 l 是切换命令；手动发一次 l，看到 rttlog=on 再重跑。' Yellow
    }

    # ---- 预热：刚关联上热点、上位机刚起来，前几秒必然有几十毫秒的瞬态，
    #      这段时间的数据不进日志、不进统计（工程上本来就要等链路稳定再测）----
    if ($Warmup -gt 0) {
        Say ("  预热      : {0} s（丢弃，等链路稳定后再开始计时）" -f $Warmup) Gray
        $wEnd = (Get-Date).AddSeconds($Warmup)
        while ((Get-Date) -lt $wEnd) { Start-Sleep -Milliseconds 200; $sp.ReadExisting() | Out-Null }
        $sp.DiscardInBuffer()
        Say '  预热结束，开始计时' Green
    }

    $t0 = Get-Date
    $next = 30
    $buf = ''
    $acked = $false
    while (((Get-Date) - $t0).TotalMinutes -lt $Minutes) {
        Start-Sleep -Milliseconds 200
        $chunk = $sp.ReadExisting()
        if (-not $chunk) { continue }
        $buf += $chunk
        while ($buf.Contains("`n")) {
            $i = $buf.IndexOf("`n")
            $ln = $buf.Substring(0, $i).TrimEnd("`r")
            $buf = $buf.Substring($i + 1)
            if ($ln.Length -eq 0) { continue }
            $sw.WriteLine($ln)
            $lineCount++
            if ($ln -match '#\s*rtt=') { $rttCount++ }
            if ($ln -match 'rtt_us\s+min=\d+\s+avg=\d+\s+max=\d+\s+n=(\d+)') { $lastN = [int]$Matches[1] }
            if ($ln -match 'ack=(\d+)') {
                $a = [int]$Matches[1]
                if ($a -gt $ackNow) { $ackNow = $a; $ackChangeAt = Get-Date }
            }
        }
        if (-not $acked -and $lastN -gt 0) {
            $acked = $true
            Say "  [ok] 已收到 ack 样本（n=$lastN），RTT 链通了" Green
        }
        $el = ((Get-Date) - $t0).TotalSeconds
        # ack 计数器 20 s 不动 = 板子根本没收到心跳回执，这时候采下去必然是 0 样本
        if (-not $ackWarned -and $el -ge 20 -and ((Get-Date) - $ackChangeAt).TotalSeconds -ge 20) {
            $ackWarned = $true
            Say '' 
            Say ('  [警告] 板子的 ack 计数 20 s 没变（ack={0}）：它没收到上位机的心跳回执。' -f $ackNow) Red
            Say '    查：① 本机 IP 是不是 192.168.4.2（不是就断网重连 DWGC-AP）' Yellow
            Say '        ② DWGC_Host.exe 是否还在跑（别关掉它的窗口）' Yellow
            Say '        ③ 防火墙有没有拦 UDP 4210' Yellow
            Say '    这轮可以先让它跑完，但大概率 0 样本、要重跑。' Yellow
            Say ''
        }
        if (-not $phaseOn -and $el -ge ($Minutes * 30)) {
            $phaseOn = $true
            $halfLine = $lineCount
            Say ''
            Say ("  ==== 前半段（静置）结束，共 {0} 行。现在开始【轻推杆】：左杆、右杆各推几圈，别猛摇，别松胶带 ====" -f $lineCount) Yellow
            Say ''
        }
        if ($el -ge $next) {
            Say ("  [{0}] {1,3}s  日志 {2,6} 行  rtt 明细 {3,5} 行  最近 hz 的 n={4}" -f
                 (Get-Date -Format 'HH:mm:ss'), $next, $lineCount, $rttCount, $lastN)
            if (-not $acked -and $next -ge 60) {
                Say '  [警告] 60 s 还没有 ack 样本：上位机没收到心跳，或被防火墙拦了 UDP 4210。' Red
            }
            $next += 30
        }
    }
}
finally {
    if ($sp -and $sp.IsOpen) { $sp.Close() }
    $sw.Close()
}

Say ''
Say "  采集结束：$lineCount 行日志，其中逐包 rtt $rttCount 行" Cyan
Say "  日志: $log"

if ($rttCount -eq 0) {
    Say ''
    Say '  [作废] 这轮没有任何 RTT 样本，算不出 P50/P95。' Red
    Say '    0 样本的含义：板子没把任何一次"心跳发出→ack 回来"配对成功。' Yellow
    Say '    最常见两个原因（按概率排）：' Yellow
    Say '      1) 板子没收到 ack —— hz 行的 ack= 不涨。查本机 IP 是否 192.168.4.2、' Yellow
    Say '         DWGC_Host.exe 是否在跑、防火墙是否拦 UDP 4210。' Yellow
    Say '      2) rtt 明细没打开 —— 上面那行 "rtt 明细" 若是警告，手动发 l 看到 rttlog=on。' Yellow
    Say '    日志已保留，排掉原因后重跑一轮即可。' Yellow
    exit 1
}

# 5) 分段统计：静置段 / 推杆段
$py = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
if (-not $py) {
    Say '  没找到 python，手动跑：python tools\rtt_stats.py <日志> --plot _t\rtt_1m.png' Yellow
    exit 0
}

function Run-Stats([string]$file, [string]$plot) {
    $argv = @('-X', 'utf8', 'D:\DWGC\tools\rtt_stats.py', $file)
    if ($plot) { $argv += @('--plot', $plot) }
    $out = (& $py @argv 2>&1 | Out-String).Trim()
    if ($out -match '样本不足') {
        Say '  （这段里没有 RTT 样本，跳过）' Yellow
    } elseif ($out) {
        Say $out Gray
    }
}

$all = [System.IO.File]::ReadAllLines($log)
$segA = Join-Path $tDir "serial_1m_rtt_${stamp}_A_still.log"
$segB = Join-Path $tDir "serial_1m_rtt_${stamp}_B_push.log"
if ($halfLine -gt 0 -and $halfLine -lt $all.Count) {
    [System.IO.File]::WriteAllLines($segA, $all[0..($halfLine-1)], (New-Object System.Text.UTF8Encoding($false)))
    [System.IO.File]::WriteAllLines($segB, $all[$halfLine..($all.Count-1)], (New-Object System.Text.UTF8Encoding($false)))
} else {
    Copy-Item -LiteralPath $log -Destination $segA -Force
}

Say ''
Say '  ======== 全程 ========' Cyan
Run-Stats $log (Join-Path $tDir "rtt_1m_${stamp}.png")

Say ''
Say '  ======== 段 A：静置 ========' Cyan
Run-Stats $segA $null

if (Test-Path -LiteralPath $segB) {
    Say ''
    Say '  ======== 段 B：推杆 ========' Cyan
    Run-Stats $segB $null
}
