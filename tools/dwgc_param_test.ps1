# dwgc_param_test.ps1 -- standalone UDP 0xA8/0xA9 parameter probe for DWGC firmware v0.9.45
#
# Run this on the PC AFTER connecting to Wi-Fi DWGC-AP (PC IP should be 192.168.4.2).
# Close DWGC_Host.exe first: this script binds local UDP port 4210 to receive 0xA9 replies.
#
# Usage (read-only, default):
#   pwsh -File D:\DWGC\tools\dwgc_param_test.ps1
#
# Write tests (each write is read back and verified):
#   pwsh -File D:\DWGC\tools\dwgc_param_test.ps1 -Profile 2
#   pwsh -File D:\DWGC\tools\dwgc_param_test.ps1 -Deadzone 90
#   pwsh -File D:\DWGC\tools\dwgc_param_test.ps1 -Mode 0
#   pwsh -File D:\DWGC\tools\dwgc_param_test.ps1 -Profile 3 -Deadzone 105 -Mode 0 -Restore
#
# Protocol (8-byte fixed):
#   req: A8 seq cmd field valL valH 0 0      cmd 0=read 1=write
#   rsp: A9 seq field valL valH result 0 0   result 0=OK 1=no field 2=out of range 3=empty profile
#   fields: 1=deadzone mV (10..400, write) 2=mode (0..2, write) 3=rail mV (RO)
#           4=profile (1..4, write) 6=fw version number (RO)

param(
  [string]$DeviceIp = "192.168.4.1",
  [int]$Port = 4210,
  [int]$TimeoutMs = 800,
  [int]$Retries = 2,
  [int]$Profile = 0,
  [int]$Deadzone = -1,
  [int]$Mode = -1,
  [switch]$Restore,
  [switch]$NoLog
)

$ErrorActionPreference = "Stop"
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logPath = "D:\DWGC\_t\param_script_$stamp.log"
$script:logLines = New-Object System.Collections.Generic.List[string]

function Out-Line([string]$s) {
  Write-Host $s
  $script:logLines.Add($s)
}

# ---- argument validation ----
if ($Profile -ne 0 -and ($Profile -lt 1 -or $Profile -gt 4)) {
  Out-Line "ERROR: -Profile must be 1..4"
  exit 2
}
if ($Deadzone -ne -1 -and ($Deadzone -lt 10 -or $Deadzone -gt 400)) {
  Out-Line "ERROR: -Deadzone must be 10..400 mV"
  exit 2
}
if ($Mode -ne -1 -and ($Mode -lt 0 -or $Mode -gt 2)) {
  Out-Line "ERROR: -Mode must be 0..2 (0=BOTH 1=HID 2=UDP+CSV)"
  exit 2
}
$doWrite = ($Profile -ne 0) -or ($Deadzone -ne -1) -or ($Mode -ne -1)

function Field-Name([int]$f) {
  switch ($f) {
    1 { "deadzone_mV" }
    2 { "mode" }
    3 { "rail_mV" }
    4 { "profile" }
    6 { "fw_version" }
    default { "field_$f" }
  }
}
function Result-Text([int]$r) {
  switch ($r) {
    0 { "OK" }
    1 { "FIELD_NOT_FOUND" }
    2 { "OUT_OF_RANGE" }
    3 { "PROFILE_EMPTY" }
    default { "UNKNOWN_$r" }
  }
}
function Value-Text([int]$f, [int]$v) {
  switch ($f) {
    2 { "{0} ({1})" -f $v, $(@("BOTH","HID","UDP+CSV")[$v]) }
    4 { "{0} ({1})" -f $v, $(@("?","race","precise","fight","custom")[$v]) }
    6 { "{0} (v0.9.{1})" -f $v, ($v - 900) }
    default { "$v" }
  }
}

# ---- bind local UDP 4210 (must be free) ----
$udp = $null
try {
  $localEp = New-Object System.Net.IPEndPoint([System.Net.IPAddress]::Any, $Port)
  $udp = New-Object System.Net.Sockets.UdpClient($localEp)
  $udp.Client.Blocking = $false
} catch {
  Out-Line "ERROR: cannot bind local UDP port $Port : $($_.Exception.Message)"
  Out-Line "Close DWGC_Host.exe (or any other 4210 listener) and run again."
  exit 3
}

$remoteEp = New-Object System.Net.IPEndPoint([System.Net.IPAddress]::Parse($DeviceIp), $Port)
$script:seq = 0
$script:rxTelemetry = 0
$script:rxHeartbeat = 0
$script:rxOther = 0

function Receive-Match([int]$wantSeq, [int]$timeoutMs) {
  $sw = [System.Diagnostics.Stopwatch]::StartNew()
  $buf = New-Object byte[] 2048
  while ($sw.ElapsedMilliseconds -lt $timeoutMs) {
    $available = $false
    try { $available = $udp.Client.Poll(10000, [System.Net.Sockets.SelectMode]::SelectRead) } catch { $available = $false }
    if (-not $available) { continue }
    $ep = New-Object System.Net.IPEndPoint([System.Net.IPAddress]::Any, 0)
    try {
      $n = $udp.Client.ReceiveFrom($buf, [ref]$ep)
    } catch {
      continue
    }
    if ($n -lt 2) { $script:rxOther++; continue }
    $magic = [int]$buf[0]
    if ($magic -eq 0xA5) { $script:rxTelemetry++; continue }
    if ($magic -eq 0xA6) { $script:rxHeartbeat++; continue }
    if ($magic -eq 0xA9 -and $n -ge 8 -and [int]$buf[1] -eq $wantSeq) {
      $field = [int]$buf[2]
      $val = ([int]$buf[3]) -bor (([int]$buf[4]) -shl 8)
      $res = [int]$buf[5]
      return [pscustomobject]@{ Got = $true; Field = $field; Val = $val; Res = $res; Src = $ep.ToString(); Ms = $sw.ElapsedMilliseconds }
    }
    $script:rxOther++
  }
  return [pscustomobject]@{ Got = $false; Field = 0; Val = 0; Res = -1; Src = ""; Ms = $timeoutMs }
}

function Send-Param([int]$cmd, [int]$field, [int]$val) {
  $script:seq = ($script:seq + 1) -band 0xFF
  if ($script:seq -eq 0) { $script:seq = 1 }
  $seq = $script:seq
  $req = [byte[]]@(0xA8, $seq, $cmd, $field, ($val -band 0xFF), (($val -shr 8) -band 0xFF), 0, 0)
  [void]$udp.Send($req, $req.Length, $remoteEp)
  $r = Receive-Match $seq $TimeoutMs
  if (-not $r.Got) {
    return [pscustomobject]@{ Ok = $false; Field = $field; Val = 0; Res = -1; Seq = $seq; Ms = $r.Ms; Raw = "NO_REPLY" }
  }
  return [pscustomobject]@{ Ok = ($r.Res -eq 0); Field = $r.Field; Val = $r.Val; Res = $r.Res; Seq = $seq; Ms = $r.Ms; Raw = (Result-Text $r.Res) }
}

function Read-Field([int]$field) {
  for ($a = 1; $a -le $Retries; $a++) {
    $r = Send-Param 0 $field 0
    if ($r.Res -ge 0) { return $r }
    Start-Sleep -Milliseconds 80
  }
  return $r
}

function Print-Read([int]$field, $r) {
  if ($r.Res -lt 0) {
    Out-Line ("{0,-14} {1,-10} NO_REPLY ({2} ms)" -f (Field-Name $field), "?", $r.Ms)
    return
  }
  $vt = Value-Text $r.Field $r.Val
  Out-Line ("{0,-14} {1,-18} {2} ({3} ms)" -f (Field-Name $field), $vt, (Result-Text $r.Res), $r.Ms)
}

Out-Line "=== DWGC param probe $stamp ==="
Out-Line "target $DeviceIp`:$Port  localPort=$Port  timeout=${TimeoutMs}ms  retries=$Retries  mode=$(if ($doWrite) { 'WRITE+VERIFY' } else { 'READ-ONLY' })"
Out-Line "NOTE: PC must be on Wi-Fi DWGC-AP (192.168.4.2); DWGC_Host.exe must be closed."

# ---- probe ----
$failed = $false
$base = @{}

$probeField = 6
$first = Read-Field $probeField
if ($first.Res -lt 0) {
  Out-Line ""
  Out-Line "NO REPLY from $DeviceIp`:$Port (UDP 0xA9)."
  Out-Line "Checklist:"
  Out-Line "  1) PC Wi-Fi is connected to DWGC-AP and PC IP is 192.168.4.2"
  Out-Line "  2) Board is powered, running v0.9.45, mode is BOTH or UDP+CSV"
  Out-Line "  3) Windows firewall allows incoming UDP $Port for pwsh"
  Out-Line "  4) DWGC_Host.exe is NOT running (it also binds UDP 4210)"
  Out-Line "Stats: telemetry0xA5=$($script:rxTelemetry) heartbeat0xA6=$($script:rxHeartbeat) other=$($script:rxOther)"
  if (-not $NoLog) {
    New-Item -ItemType Directory -Force -Path (Split-Path $logPath) | Out-Null
    $script:logLines | Set-Content -LiteralPath $logPath -Encoding UTF8
    Out-Line "log: $logPath"
  }
  $udp.Close()
  exit 1
}

Out-Line ""
Out-Line "--- current parameters ---"
foreach ($f in @(1, 2, 3, 4, 6)) {
  $r = if ($f -eq $probeField) { $first } else { Read-Field $f }
  if ($r.Res -eq 0) { $base[$f] = $r.Val }
  Print-Read $f $r
  if ($r.Res -lt 0 -or $r.Res -ne 0) { $failed = $true }
}

if ($doWrite) {
  Out-Line ""
  Out-Line "--- write tests (verified by read-back) ---"
  $steps = @()
  if ($Profile -ne 0)  { $steps += @{ Field = 4; Val = $Profile;  Label = "profile" } }
  if ($Deadzone -ne -1) { $steps += @{ Field = 1; Val = $Deadzone; Label = "deadzone_mV" } }
  if ($Mode -ne -1)    { $steps += @{ Field = 2; Val = $Mode;     Label = "mode" } }

  foreach ($s in $steps) {
    $w = Send-Param 1 $s.Field $s.Val
    if (-not $w.Ok) {
      Out-Line ("WRITE {0,-12} <- {1} : FAIL [{2}]" -f $s.Label, $s.Val, $w.Raw)
      $failed = $true
      continue
    }
    $rb = Read-Field $s.Field
    if ($rb.Res -eq 0 -and $rb.Val -eq $s.Val) {
      Out-Line ("WRITE {0,-12} <- {1} : OK (readback {2})" -f $s.Label, $s.Val, (Value-Text $rb.Field $rb.Val))
    } else {
      Out-Line ("WRITE {0,-12} <- {1} : FAIL readback={2} res={3}" -f $s.Label, $s.Val, $rb.Val, (Result-Text $rb.Res))
      $failed = $true
    }
  }

  Out-Line ""
  Out-Line "--- after write ---"
  foreach ($f in @(1, 2, 3, 4, 6)) {
    $r = Read-Field $f
    Print-Read $f $r
    if ($r.Res -ne 0) { $failed = $true }
  }

  if ($Restore) {
    Out-Line ""
    Out-Line "--- restore baseline ---"
    if ($base.ContainsKey(4) -and $Profile -ne 0) {
      $w = Send-Param 1 4 $base[4]
      Out-Line ("restore profile -> {0} : {1}" -f (Value-Text 4 $base[4]), $w.Raw)
    }
    if ($base.ContainsKey(1) -and $Deadzone -ne -1) {
      $w = Send-Param 1 1 $base[1]
      Out-Line ("restore deadzone -> {0} : {1}" -f $base[1], $w.Raw)
    }
    if ($base.ContainsKey(2) -and $Mode -ne -1) {
      $w = Send-Param 1 2 $base[2]
      Out-Line ("restore mode -> {0} : {1}" -f (Value-Text 2 $base[2]), $w.Raw)
    }
    Out-Line ""
    Out-Line "--- after restore ---"
    foreach ($f in @(1, 2, 4)) {
      $r = Read-Field $f
      Print-Read $f $r
      if ($r.Res -eq 0 -and $base.ContainsKey($f) -and $r.Val -ne $base[$f]) {
        Out-Line ("MISMATCH after restore: field {0} expected {1} got {2}" -f $f, $base[$f], $r.Val)
        $failed = $true
      }
    }
  }
}

Out-Line ""
Out-Line ("Stats: telemetry0xA5={0} heartbeat0xA6={1} other={2}" -f $script:rxTelemetry, $script:rxHeartbeat, $script:rxOther)
if ($failed) {
  Out-Line "RESULT: FAIL (see lines above)"
} else {
  Out-Line "RESULT: PASS"
}

if (-not $NoLog) {
  New-Item -ItemType Directory -Force -Path (Split-Path $logPath) | Out-Null
  $script:logLines | Set-Content -LiteralPath $logPath -Encoding UTF8
  Out-Line "log: $logPath"
}
$udp.Close()
if ($failed) { exit 1 } else { exit 0 }