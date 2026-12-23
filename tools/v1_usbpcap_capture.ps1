<#
v1_usbpcap_capture.ps1  —  DWGC v0.9.57 实机验证 V-1「HID 刷新率观测」抓包 + 判定脚本

适用：Windows PowerShell 5.1（不需要 pwsh，不需要管理员，除非 USBPcap 提示权限不足）。

前置条件
  1) 已重启过 Windows，USBPcap 驱动生效（tshark -D 能看到 \\.\USBPcap1 …）。
  2) 板子通过 OTG 口插在电脑 USB 口上（HID 枚举正常），串口日志口是 COM16。
  3) tshark 在 D:\Tools\Wireshark\tshark.exe。

用法（每个工况各跑一次，每次 60 s：前 30 s 手不要碰摇杆，后 30 s 匀速来回推左摇杆）
  C1：电脑 Wi-Fi 已连 DWGC-AP，且 DWGC_Host.exe 正在运行（回 ack）；串口 m 切到 BOTH（回显 output mode = 0）
      powershell -NoProfile -ExecutionPolicy Bypass -File D:\DWGC\tools\v1_usbpcap_capture.ps1 -Mode C1
  C2：电脑不连 DWGC-AP，不开上位机；串口 m 切到 BOTH（output mode = 0）
      powershell -NoProfile -ExecutionPolicy Bypass -File D:\DWGC\tools\v1_usbpcap_capture.ps1 -Mode C2
  C3：电脑不连 DWGC-AP；串口 m 切到 HID only（回显 HID only (game controller)，output mode = 1）
      powershell -NoProfile -ExecutionPolicy Bypass -File D:\DWGC\tools\v1_usbpcap_capture.ps1 -Mode C3
  三个都跑完后比对跨工况 P95 互差（≤1 ms）：
      powershell -NoProfile -ExecutionPolicy Bypass -File D:\DWGC\tools\v1_usbpcap_capture.ps1 -Compare
  不接硬件自检脚本逻辑：
      powershell -NoProfile -ExecutionPolicy Bypass -File D:\DWGC\tools\v1_usbpcap_capture.ps1 -SelfTest

输出（D:\DWGC\_t）
  20261223-V1-<工况>-usb.pcapng        原始抓包（60 s，USBPcap）
  20261223-V1-<工况>-ts.txt            HID IN 报告的 frame.time_epoch（每行一条，供复查）
  20261223-V1-<工况>-ts.summary.txt    统计 + 逐条判据 PASS/FAIL（机器可读 MOVING/STATIC 行）
  20261223-V1-compare.summary.txt      -Compare 生成的三工况比对
#>
[CmdletBinding()]
param(
    [ValidateSet('C1', 'C2', 'C3')]
    [string]$Mode,
    [switch]$Compare,
    [switch]$SelfTest,
    [string]$Interface = 'auto',
    [int]$Duration = 60,
    [int]$StaticSeconds = 30,
    [string]$Tshark = 'D:\Tools\Wireshark\tshark.exe',
    [string]$OutDir = 'D:\DWGC\_t',
    [string]$Prefix = '20261223-V1'
)

$ErrorActionPreference = 'Stop'
$Inv = [System.Globalization.CultureInfo]::InvariantCulture

# ---------------------------------------------------------------- helpers
function Get-EpochList {
    param([string]$Pcap, [string]$Filter)
    $list = New-Object 'System.Collections.Generic.List[double]'
    $out = & $Tshark -r $Pcap -Y $Filter -T fields -e frame.time_epoch 2>$null
    if ($null -ne $out) {
        foreach ($l in $out) {
            $str = ([string]$l).Trim()
            if ($str -ne '') {
                $v = 0.0
                if ([double]::TryParse($str, [System.Globalization.NumberStyles]::Float, $Inv, [ref]$v)) { $list.Add($v) }
            }
        }
    }
    return $list
}

function Get-SegmentStats {
    param([double[]]$Times, [double]$SpanSec)
    $st = @{ cnt = 0; fps = 0.0; mean = 0.0; p50 = 0.0; p95 = 0.0; p99 = 0.0; min = 0.0; max = 0.0 }
    $cnt = 0
    if ($null -ne $Times) { $cnt = $Times.Length }
    $st.cnt = $cnt
    if ($cnt -gt 0 -and $SpanSec -gt 0) { $st.fps = $cnt / $SpanSec }
    if ($cnt -lt 2) { return $st }
    $d = New-Object 'System.Collections.Generic.List[double]'
    for ($i = 1; $i -lt $cnt; $i++) { $d.Add((($Times[$i] - $Times[$i - 1]) * 1000.0)) }
    $sorted = $d.ToArray()
    [Array]::Sort($sorted)
    $n = $sorted.Length
    $sum = 0.0
    for ($i = 0; $i -lt $n; $i++) { $sum += $sorted[$i] }
    $st.mean = $sum / $n
    $st.min = $sorted[0]
    $st.max = $sorted[$n - 1]
    $st.p50 = $sorted[[int][math]::Floor($n / 2)]
    $st.p95 = $sorted[[math]::Min($n - 1, [int][math]::Floor($n * 0.95))]
    $st.p99 = $sorted[[math]::Min($n - 1, [int][math]::Floor($n * 0.99))]
    return $st
}

function Get-V1Judge {
    param([double[]]$Ts, [int]$Duration, [int]$StaticSeconds)
    $split = $Ts[0] + $StaticSeconds
    $static = @()
    $moving = @()
    foreach ($t in $Ts) {
        if ($t -lt $split) { $static += $t } else { $moving += $t }
    }
    $sSpan = $split - $Ts[0]
    $mSpan = ($Ts[0] + $Duration) - $split
    $ss = Get-SegmentStats -Times ([double[]]$static) -SpanSec $sSpan
    $ms = Get-SegmentStats -Times ([double[]]$moving) -SpanSec $mSpan

    $outliers = 0
    $shortCnt = 0
    for ($i = 1; $i -lt $static.Count; $i++) {
        $dv = ($static[$i] - $static[$i - 1]) * 1000.0
        if ($dv -lt 90.0 -or $dv -gt 110.0) { $outliers++ }
        if ($dv -le 6.0) { $shortCnt++ }
    }
    $expect = $StaticSeconds * 10
    $checks = [ordered]@{}
    $checks['static_interval_within_100pm10ms'] = ($ss.cnt -ge 2 -and $outliers -eq 0)
    $checks['static_no_le6ms_burst']            = ($ss.cnt -ge 2 -and $shortCnt -eq 0)
    $checks['static_count_about_10_per_s']      = ($ss.cnt -ge [int]($expect * 0.9) -and $ss.cnt -le [int]($expect * 1.1))
    $checks['moving_p50_le_5.5ms']              = ($ms.cnt -ge 2 -and $ms.p50 -le 5.5)
    $checks['moving_p95_le_6.5ms']              = ($ms.cnt -ge 2 -and $ms.p95 -le 6.5)
    $checks['moving_max_le_12ms']               = ($ms.cnt -ge 2 -and $ms.max -le 12.0)
    $checks['moving_rate_ge_150fps']            = ($ms.fps -ge 150.0)
    $pass = $true
    foreach ($k in $checks.Keys) { if (-not $checks[$k]) { $pass = $false } }
    return [pscustomobject]@{
        Static = $ss; Moving = $ms; Outliers = $outliers; ShortCnt = $shortCnt;
        Checks = $checks; Pass = $pass; ExpectedStatic = $expect
    }
}

function Format-V1Summary {
    param($Judge, [string[]]$Header)
    $L = New-Object 'System.Collections.Generic.List[string]'
    foreach ($h in $Header) { $L.Add($h) }
    $s = $Judge.Static
    $m = $Judge.Moving
    $L.Add(('STATIC  cnt={0} fps={1:F1} mean_ms={2:F2} p50_ms={3:F2} p95_ms={4:F2} min_ms={5:F2} max_ms={6:F2} out_of_90_110={7} intervals_le_6ms={8}' -f $s.cnt, $s.fps, $s.mean, $s.p50, $s.p95, $s.min, $s.max, $Judge.Outliers, $Judge.ShortCnt))
    $L.Add(('MOVING  cnt={0} fps={1:F1} mean_ms={2:F2} p50_ms={3:F2} p95_ms={4:F2} min_ms={5:F2} max_ms={6:F2}' -f $m.cnt, $m.fps, $m.mean, $m.p50, $m.p95, $m.min, $m.max))
    $L.Add(('CHECK static_interval_within_100pm10ms: {0}  (outliers={1}; band 90.0-110.0 ms)' -f $(if ($Judge.Checks['static_interval_within_100pm10ms']) { 'PASS' } else { 'FAIL' }), $Judge.Outliers))
    $L.Add(('CHECK static_no_le6ms_burst: {0}  (intervals <= 6 ms: {1})' -f $(if ($Judge.Checks['static_no_le6ms_burst']) { 'PASS' } else { 'FAIL' }), $Judge.ShortCnt))
    $L.Add(('CHECK static_count_about_10_per_s: {0}  (cnt={1}, expect ~{2} for {3} s static; 提示词 600 条对应整段 60 s 静止)' -f $(if ($Judge.Checks['static_count_about_10_per_s']) { 'PASS' } else { 'FAIL' }), $s.cnt, $Judge.ExpectedStatic, $StaticSeconds))
    $L.Add(('CHECK moving_p50_le_5.5ms: {0}  (p50={1:F2} ms)' -f $(if ($Judge.Checks['moving_p50_le_5.5ms']) { 'PASS' } else { 'FAIL' }), $m.p50))
    $L.Add(('CHECK moving_p95_le_6.5ms: {0}  (p95={1:F2} ms)' -f $(if ($Judge.Checks['moving_p95_le_6.5ms']) { 'PASS' } else { 'FAIL' }), $m.p95))
    $L.Add(('CHECK moving_max_le_12ms: {0}  (max={1:F2} ms)' -f $(if ($Judge.Checks['moving_max_le_12ms']) { 'PASS' } else { 'FAIL' }), $m.max))
    $L.Add(('CHECK moving_rate_ge_150fps: {0}  (fps={1:F1})' -f $(if ($Judge.Checks['moving_rate_ge_150fps']) { 'PASS' } else { 'FAIL' }), $m.fps))
    if ($Judge.Pass) { $L.Add('VERDICT=PASS') } else { $L.Add('VERDICT=FAIL') }
    return $L
}

function Get-UsbpcapInterfaces {
    $list = New-Object 'System.Collections.Generic.List[string]'
    $out = & $Tshark -D 2>$null
    if ($null -ne $out) {
        foreach ($line in $out) {
            if (([string]$line) -match '^\s*\d+\.\s+(\S*USBPcap\S*)') { $list.Add($Matches[1]) }
        }
    }
    return $list
}

function Show-DriverState {
    $svc = $null
    try { $svc = Get-CimInstance Win32_SystemDriver -Filter "Name='USBPcap'" -ErrorAction SilentlyContinue } catch { }
    if ($null -eq $svc) { Write-Host '[driver] USBPcap driver service: NOT FOUND' }
    else { Write-Host ('[driver] USBPcap driver service: state={0} started={1}' -f $svc.State, $svc.Started) }
}

function Exit-WithCode([int]$code) { exit $code }

# ---------------------------------------------------------------- SelfTest
if ($SelfTest) {
    $t0 = [double]([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()) / 1000.0
    $ts = New-Object 'System.Collections.Generic.List[double]'
    for ($i = 0; $i -lt 300; $i++) { $ts.Add($t0 + $i * 0.100 + 0.0003 * [math]::Sin($i)) }
    for ($i = 0; $i -lt 6000; $i++) { $ts.Add($t0 + 30.0 + $i * 0.005 + 0.0004 * [math]::Cos($i)) }
    $j = Get-V1Judge -Ts ([double[]]$ts.ToArray()) -Duration 60 -StaticSeconds 30
    $lines = Format-V1Summary -Judge $j -Header @('# SELF TEST synthetic timestamps (300 static @100 ms + 6000 moving @5 ms)')
    foreach ($l in $lines) { Write-Host $l }
    if ($j.Pass) { Write-Host 'SELFTEST=PASS'; Exit-WithCode 0 } else { Write-Host 'SELFTEST=FAIL'; Exit-WithCode 1 }
}

# ---------------------------------------------------------------- Compare
if ($Compare) {
    $rows = @()
    $ok = $true
    foreach ($mName in @('C1', 'C2', 'C3')) {
        $f = Join-Path $OutDir ($Prefix + '-' + $mName + '-ts.summary.txt')
        if (-not (Test-Path $f)) {
            Write-Host ('[compare] MISSING summary for {0}: {1}' -f $mName, $f)
            $ok = $false
            $rows += [pscustomobject]@{ Mode = $mName; StaticCnt = ''; StaticP95 = ''; MovingCnt = ''; MovingP95 = ''; MovingMax = ''; Fps = ''; Verdict = 'MISSING' }
            continue
        }
        $txt = [System.IO.File]::ReadAllText($f)
        $sCnt = ''; $sP95 = ''; $mCnt = ''; $mP95 = ''; $mMax = ''; $fps = ''; $verdict = 'UNKNOWN'
        $mm = [regex]::Match($txt, '(?m)^STATIC\s+cnt=(\d+)\s+fps=[\d.]+\s+mean_ms=[\d.]+\s+p50_ms=([\d.]+)\s+p95_ms=([\d.]+)')
        if ($mm.Success) { $sCnt = $mm.Groups[1].Value; $sP95 = $mm.Groups[3].Value }
        $mm = [regex]::Match($txt, '(?m)^MOVING\s+cnt=(\d+)\s+fps=([\d.]+)\s+mean_ms=[\d.]+\s+p50_ms=[\d.]+\s+p95_ms=([\d.]+)\s+min_ms=[\d.]+\s+max_ms=([\d.]+)')
        if ($mm.Success) { $mCnt = $mm.Groups[1].Value; $fps = $mm.Groups[2].Value; $mP95 = $mm.Groups[3].Value; $mMax = $mm.Groups[4].Value }
        $mm = [regex]::Match($txt, '(?m)^VERDICT=(\w+)')
        if ($mm.Success) { $verdict = $mm.Groups[1].Value }
        if ($mP95 -eq '') { $verdict = 'UNPARSED' }
        $rows += [pscustomobject]@{ Mode = $mName; StaticCnt = $sCnt; StaticP95 = $sP95; MovingCnt = $mCnt; MovingP95 = $mP95; MovingMax = $mMax; Fps = $fps; Verdict = $verdict }
    }
    $p95s = @()
    $allPass = $ok
    foreach ($r in $rows) {
        if ($r.Verdict -eq 'PASS') { $p95s += [double]::Parse($r.MovingP95, $Inv) } else { $allPass = $false }
    }
    $spread = $null
    if ($p95s.Count -eq 3) { $spread = ($p95s | Measure-Object -Maximum).Maximum - ($p95s | Measure-Object -Minimum).Minimum }
    $crossPass = ($null -ne $spread -and $spread -le 1.0)
    $out = New-Object 'System.Collections.Generic.List[string]'
    $out.Add('# V-1 cross-mode compare  ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
    foreach ($r in $rows) {
        $out.Add(('MODE {0}  static_cnt={1} static_p95_ms={2}  moving_cnt={3} moving_p95_ms={4} moving_max_ms={5} fps={6}  verdict={7}' -f $r.Mode, $r.StaticCnt, $r.StaticP95, $r.MovingCnt, $r.MovingP95, $r.MovingMax, $r.Fps, $r.Verdict))
    }
    if ($null -ne $spread) {
        $out.Add(('CROSS moving_p95_spread_ms={0:F2}  (criterion <= 1.00 ms, 改前 C2 为 100 ms 量级)' -f $spread))
        if ($crossPass) { $out.Add('CROSS_CHECK_P95_SPREAD=PASS') } else { $out.Add('CROSS_CHECK_P95_SPREAD=FAIL') }
    } else {
        $out.Add('CROSS_CHECK_P95_SPREAD=NA (need all three summaries with VERDICT=PASS parsed)')
        $crossPass = $false
    }
    if ($allPass -and $crossPass) { $out.Add('VERDICT=PASS') } else { $out.Add('VERDICT=FAIL') }
    foreach ($l in $out) { Write-Host $l }
    [System.IO.File]::WriteAllLines((Join-Path $OutDir ($Prefix + '-compare.summary.txt')), [string[]]$out.ToArray(), (New-Object System.Text.UTF8Encoding($true)))
    if ($allPass -and $crossPass) { Exit-WithCode 0 } else { Exit-WithCode 1 }
}

if (-not $Mode) {
    Write-Host 'Usage: v1_usbpcap_capture.ps1 -Mode C1|C2|C3 [-Interface \\.\USBPcapN] | -Compare | -SelfTest'
    Exit-WithCode 2
}
if (-not (Test-Path $Tshark)) { Write-Host ('[error] tshark not found: ' + $Tshark); Exit-WithCode 2 }
if (-not (Test-Path $OutDir)) { Write-Host ('[error] output dir not found: ' + $OutDir); Exit-WithCode 2 }

# ---------------------------------------------------------------- 0. preflight
Write-Host '===== V-1 USBPcap capture ====='
$ifaces = Get-UsbpcapInterfaces
if ($ifaces.Count -eq 0) {
    Write-Host '[preflight] tshark -D shows NO USBPcap interface.'
    Show-DriverState
    Write-Host '[preflight] USBPcap 未生效：请先重启 Windows（USBPcap 是 USB 类上层过滤驱动，装完不重启不会出接口），'
    Write-Host '           重启后先确认 tshark -D 能看到 \\.\USBPcap1，再重新运行本脚本。'
    Exit-WithCode 3
}
Write-Host ('[preflight] USBPcap interfaces: ' + ($ifaces -join ', '))
Show-DriverState

$ifc = ''
if ($Interface -ne 'auto') {
    $ifc = $Interface
} elseif ($ifaces.Count -eq 1) {
    $ifc = $ifaces[0]
} else {
    Write-Host '[probe] multiple USBPcap interfaces, probing 4 s each for a ~100 ms heartbeat HID device ...'
    $probeFile = Join-Path $env:TEMP 'dwgc_v1_probe.pcapng'
    $hits = @()
    foreach ($cand in $ifaces) {
        if (Test-Path $probeFile) { Remove-Item -Force $probeFile }
        & $Tshark -i $cand -a duration:4 -w $probeFile -q 2>$null | Out-Null
        if (-not (Test-Path $probeFile)) { Write-Host ('  ' + $cand + ' : probe failed'); continue }
        $pt = Get-EpochList -Pcap $probeFile -Filter 'usb.transfer_type==0x01 && usb.endpoint_address.direction==1'
        $pst = Get-SegmentStats -Times ([double[]]$pt.ToArray()) -SpanSec 4
        Write-Host ('  {0} : IN-interrupt reports={1} median={2:F1} ms' -f $cand, $pst.cnt, $pst.p50)
        if ($pst.cnt -ge 15 -and $pst.p50 -ge 85.0 -and $pst.p50 -le 115.0) { $hits += $cand }
    }
    if ($hits.Count -eq 1) {
        $ifc = $hits[0]
        Write-Host ('[probe] picked ' + $ifc)
    } else {
        Write-Host ('[probe] candidates with ~100 ms heartbeat: ' + ($hits -join ', ') + ' -> cannot auto-pick; re-run with -Interface \\.\USBPcapN')
        Exit-WithCode 2
    }
}
Write-Host ('[preflight] capture interface = ' + $ifc)

# ---------------------------------------------------------------- 1. manual checklist
Write-Host ''
Write-Host '【请人工执行：以下准备做好后再按 Enter 开始 60 s 采集】'
if ($Mode -eq 'C1') {
    Write-Host '  C1  BOTH-有客户端 : 电脑 Wi-Fi 已连 DWGC-AP(密码 dwgc1234)；DWGC_Host.exe 正在运行并回 ack；串口(COM16) m 切到 BOTH，回显 "# output mode = 0 : BOTH (HID + UDP)"'
}
if ($Mode -eq 'C2') {
    Write-Host '  C2  BOTH-无客户端 : 电脑不要连 DWGC-AP；不要开 DWGC_Host.exe；串口(COM16) m 切到 BOTH，回显 "# output mode = 0 : BOTH (HID + UDP)"'
}
if ($Mode -eq 'C3') {
    Write-Host '  C3  HID-only      : 电脑不要连 DWGC-AP；串口(COM16) m 切到 HID only，回显 "# output mode = 1 : HID only (game controller)"'
}
Write-Host '  板子 OTG 插在电脑 USB 口上并已枚举为 HID 游戏控制器；采集期间不要拔插。'
Write-Host ('  开始后会先提示「手离开摇杆」' + $StaticSeconds + ' s（测心跳 100 ms），然后提示「匀速来回推左摇杆」直到 ' + $Duration + ' s 结束。')
Write-Host ''
Read-Host '准备好后按 Enter 开始（Ctrl+C 放弃）'

# ---------------------------------------------------------------- 2. capture
if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Path $OutDir | Out-Null }
$pcap = Join-Path $OutDir ($Prefix + '-' + $Mode + '-usb.pcapng')
$tsTxt = Join-Path $OutDir ($Prefix + '-' + $Mode + '-ts.txt')
$sumTxt = Join-Path $OutDir ($Prefix + '-' + $Mode + '-ts.summary.txt')
if (Test-Path $pcap) { Remove-Item -Force $pcap }

$argList = @('-i', $ifc, '-a', ('duration:' + $Duration), '-w', $pcap, '-q')
$proc = Start-Process -FilePath $Tshark -ArgumentList $argList -PassThru -WindowStyle Hidden
$tStart = Get-Date
Write-Host ('[capture] started tshark pid=' + $proc.Id + '  -> ' + $pcap)
Write-Host ('[t=0s] 【请人工执行：手离开摇杆，不要碰任何按键/推杆，保持 ' + $StaticSeconds + ' s（静止段/心跳）】')
$phase2 = $false
while (-not $proc.HasExited) {
    $el = ((Get-Date) - $tStart).TotalSeconds
    if (-not $phase2 -and $el -ge $StaticSeconds) {
        $phase2 = $true
        Write-Host ('[t=' + [int]$el + 's] 【请人工执行：开始匀速来回推左摇杆，持续到采集结束（推杆段/5 ms 节拍）】')
    }
    Start-Sleep -Milliseconds 200
}
$elapsed = ((Get-Date) - $tStart).TotalSeconds
Write-Host ('[capture] tshark exited after {0:F1} s, exit=' + $proc.ExitCode) -f $elapsed
Write-Host ('[t=end] 采集结束，手可以松开摇杆。')
if (-not (Test-Path $pcap)) { Write-Host '[error] pcap not created'; Exit-WithCode 4 }
Write-Host ('[capture] pcap size = {0:N0} bytes' -f (Get-Item $pcap).Length)

# ---------------------------------------------------------------- 3. extract HID IN report times
$filterStrict = 'usb.idVendor==0x303a && usb.idProduct==0x1001 && usb.transfer_type==0x01 && usb.endpoint_address.direction==1'
$tsList = Get-EpochList -Pcap $pcap -Filter $filterStrict
$usedFilter = $filterStrict
if ($tsList.Count -lt 5) {
    # 抓包从运行中途开始，pcap 内可能没有设备描述符 -> usb.idVendor 解析不到；退化为按设备地址过滤
    Write-Host ('[extract] VID/PID filter matched only ' + $tsList.Count + ' reports; fallback to device_address grouping ...')
    $out = & $Tshark -r $pcap -Y 'usb.transfer_type==0x01 && usb.endpoint_address.direction==1' -T fields -e frame.time_epoch -e usb.device_address 2>$null
    $groups = @{}
    if ($null -ne $out) {
        foreach ($l in $out) {
            $parts = ([string]$l).Trim() -split "`t"
            if ($parts.Length -lt 2) { continue }
            $v = 0.0
            if (-not [double]::TryParse($parts[0], [System.Globalization.NumberStyles]::Float, $Inv, [ref]$v)) { continue }
            $addr = $parts[1].Trim()
            if (-not $groups.ContainsKey($addr)) { $groups[$addr] = New-Object 'System.Collections.Generic.List[double]' }
            $groups[$addr].Add($v)
        }
    }
    $bestAddr = ''
    $bestCnt = 0
    foreach ($k in $groups.Keys) {
        Write-Host ('  device_address {0}: {1} IN-interrupt reports' -f $k, $groups[$k].Count)
        if ($groups[$k].Count -gt $bestCnt) { $bestCnt = $groups[$k].Count; $bestAddr = $k }
    }
    if ($bestAddr -eq '' -or $bestCnt -lt 100) { Write-Host '[error] no usable HID IN reports in pcap (is the board on this hub / HID enumerated?)'; Exit-WithCode 4 }
    $tsList = $groups[$bestAddr]
    $usedFilter = ('usb.transfer_type==0x01 && usb.endpoint_address.direction==1 && usb.device_address==' + $bestAddr + '  (relaxed: pcap had no descriptor for VID/PID match)')
    Write-Host ('[extract] using device_address=' + $bestAddr + ' (' + $tsList.Count + ' reports)')
}
if ($tsList.Count -lt 100) { Write-Host ('[error] too few HID IN reports: ' + $tsList.Count); Exit-WithCode 4 }

$tsArr = [double[]]$tsList.ToArray()
$outLines = New-Object 'System.Collections.Generic.List[string]'
foreach ($x in $tsArr) { $outLines.Add($x.ToString('F6', $Inv)) }
[System.IO.File]::WriteAllLines($tsTxt, [string[]]$outLines.ToArray(), (New-Object System.Text.UTF8Encoding($false)))
Write-Host ('[extract] ' + $tsArr.Length + ' HID IN report timestamps -> ' + $tsTxt)

# ---------------------------------------------------------------- 4. judge
$judge = Get-V1Judge -Ts $tsArr -Duration $Duration -StaticSeconds $StaticSeconds
$header = @(
    ('# V-1 HID report interval  mode={0}  time={1}' -f $Mode, (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')),
    ('# pcap=' + $pcap),
    ('# ts=' + $tsTxt),
    ('# filter=' + $usedFilter),
    ('# duration={0}s static={1}s moving={2}s' -f $Duration, $StaticSeconds, ($Duration - $StaticSeconds))
)
$lines = Format-V1Summary -Judge $judge -Header $header
foreach ($l in $lines) { Write-Host $l }
[System.IO.File]::WriteAllLines($sumTxt, [string[]]$lines.ToArray(), (New-Object System.Text.UTF8Encoding($true)))
Write-Host ('[done] summary -> ' + $sumTxt)
if ($judge.Pass) { Exit-WithCode 0 } else { Exit-WithCode 1 }