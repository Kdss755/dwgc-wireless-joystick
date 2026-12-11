param([int]$Seconds = 70, [string]$Tag = 'link')
$ErrorActionPreference = 'Stop'
$root = 'D:\DWGC'
$netsh = "$env:SystemRoot\System32\netsh.exe"
$csv = Join-Path $root "_t\udp_$Tag.csv"
$con = Join-Path $root "_t\udp_${Tag}_console.txt"
$ser = Join-Path $root "_t\serial_$Tag.log"
$wlanLog = Join-Path $root "_t\wlan_$Tag.log"

# ---- 开局自检：本机必须在 192.168.4.x ----
$ip = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.InterfaceAlias -like 'WLAN*' } | Select-Object -First 1).IPAddress
if (-not $ip -or $ip -notlike '192.168.4.*') {
  "ERROR: local WLAN IP is [$ip], not 192.168.4.x."
  "Connect to DWGC-AP first, then run again."
  Read-Host 'Press Enter to close'
  exit 1
}
"[{0}] WLAN IP = {1}  OK" -f (Get-Date).ToString('HH:mm:ss'), $ip
$sig = (& $netsh wlan show interfaces 2>&1 | Select-String -Pattern 'SSID|信号|Signal|Rssi|通道|Channel|接收速率|Receive rate') -join ' | '
"[{0}] {1}" -f (Get-Date).ToString('HH:mm:ss'), $sig
Add-Content -LiteralPath $wlanLog -Value ("[{0}] START ip={1}  {2}" -f (Get-Date).ToString('HH:mm:ss'), $ip, $sig)

$py = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
if (-not $py) {
  $cand = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
  if (Test-Path -LiteralPath $cand) { $py = $cand }
}
if (-not $py) { "ERROR: python.exe not found."; Read-Host 'Press Enter to close'; exit 1 }
$pyArgs = @('-u', (Join-Path $root 'tools\udp_recv.py'), $csv)
$proc = Start-Process -FilePath $py -ArgumentList $pyArgs -RedirectStandardOutput $con -NoNewWindow -PassThru
Start-Sleep -Milliseconds 500
$port = New-Object System.IO.Ports.SerialPort 'COM14',115200,'None',8,'One'
$port.DtrEnable = $false
$port.RtsEnable = $false
$port.ReadBufferSize = 65536
$port.Open()
"[{0}] COM14 open. Capturing {1} s (tag={2})." -f (Get-Date).ToString('HH:mm:ss'), $Seconds, $Tag
""
"  Do ALL of these before the timer ends. Order and timing are yours:"
"    1) LEFT stick : up / down / left / right, each to the end, 2 times"
"    2) RIGHT stick: up / down / left / right, each to the end, 2 times"
"    3) TRIGGER    : pull to the end, 3 times"
"    4) BUTTONS    : press A, B, C once each"
""
$sb = New-Object System.Text.StringBuilder
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$next = 10
$warned = $false
while ($sw.Elapsed.TotalSeconds -lt $Seconds) {
  if ($port.BytesToRead -gt 0) { [void]$sb.Append($port.ReadExisting()) } else { Start-Sleep -Milliseconds 20 }
  if ($sw.Elapsed.TotalSeconds -ge $next) {
    $rows = (Get-Content -LiteralPath $csv -ErrorAction SilentlyContinue | Measure-Object -Line).Lines - 1
    if ($null -eq $rows -or $rows -lt 0) { $rows = 0 }
    $curIp = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.InterfaceAlias -like 'WLAN*' } | Select-Object -First 1).IPAddress
    "[{0}] {1,3} s   udp frames={2}   wlan_ip={3}" -f (Get-Date).ToString('HH:mm:ss'), $next, $rows, $curIp
    $w = (& $netsh wlan show interfaces 2>&1 | Select-String -Pattern 'SSID|信号|Signal|Rssi|通道|Channel|接收速率|Receive rate') -join ' | '
    Add-Content -LiteralPath $wlanLog -Value ("[{0}] {1,3}s  {2}" -f (Get-Date).ToString('HH:mm:ss'), $next, $w)
    if (-not $warned -and ($curIp -notlike '192.168.4.*')) { "WARN: left DWGC-AP in the middle of the run!"; $warned = $true }
    $next += 10
  }
}
$port.Close()
[System.IO.File]::WriteAllText($ser, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))
if (-not $proc.HasExited) { Stop-Process -Id $proc.Id -Force }
Start-Sleep -Milliseconds 400
$rows2 = (Get-Content -LiteralPath $csv -ErrorAction SilentlyContinue | Measure-Object -Line).Lines - 1
if ($null -eq $rows2 -or $rows2 -lt 0) { $rows2 = 0 }
"[{0}] done: udp frames={1}, serial lines={2}" -f (Get-Date).ToString('HH:mm:ss'), $rows2, (($sb.ToString() -split "`r`n" | Where-Object { $_ -ne '' }).Count)
"files:"
"  $csv"
"  $ser"
"  $wlanLog"
Read-Host 'Press Enter to close'