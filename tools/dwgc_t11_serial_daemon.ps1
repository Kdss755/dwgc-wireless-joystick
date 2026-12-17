param(
  [string]$OutLog = ("D:\DWGC\_t\m32_t11_serial_{0}.log" -f (Get-Date -Format 'yyyyMMdd_HHmmss')),
  [int]$DurationSec = 1800,
  [string]$CmdFile = 'D:\DWGC\_t\t11_serial_cmd.txt',
  [string]$CmdAck  = 'D:\DWGC\_t\t11_serial_ack.txt'
)
# Keep one native-USB serial session open for the whole T11-3 run.
# Closing this port re-enters download mode on this board, so never close between steps.
$ErrorActionPreference = 'Stop'
$es = 'C:\Users\Admin\AppData\Local\Arduino15\packages\esp32\tools\esptool_py\5.3.0\esptool.exe'
function Get-Ports { @([System.IO.Ports.SerialPort]::GetPortNames() | Where-Object { $_ }) }
$ports = Get-Ports
if (-not ($ports -contains 'COM16')) {
  $pn = $ports | Select-Object -First 1
  if (-not $pn) { throw 'no COM port found' }
  & $es --chip esp32s3 --port $pn --baud 921600 --before default_reset --after hard_reset flash-id *> $null
  Start-Sleep -Seconds 2
  $ports = Get-Ports
}
$portName = ($ports | Where-Object { $_ -eq 'COM16' } | Select-Object -First 1)
if (-not $portName) { $portName = $ports | Select-Object -First 1 }
if (-not $portName) { throw 'no application COM port after reset' }

$serial = New-Object System.IO.Ports.SerialPort $portName,115200,'None',8,'One'
$serial.DtrEnable = $true
$serial.RtsEnable = $false
$serial.ReadTimeout = 100
$serial.Open()
$deadline = (Get-Date).AddSeconds($DurationSec)
$buf = ''
$sw = [System.Diagnostics.Stopwatch]::StartNew()
function Log-Write([string]$line) {
  Add-Content -LiteralPath $OutLog -Value $line -Encoding UTF8
}
Log-Write ("# host: serial daemon start port={0} at {1}" -f $portName, (Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff'))
try {
  while ((Get-Date) -lt $deadline) {
    if (Test-Path -LiteralPath $CmdFile) {
      try {
        $cmd = (Get-Content -LiteralPath $CmdFile -Raw -ErrorAction Stop).Trim()
        Remove-Item -LiteralPath $CmdFile -Force -ErrorAction SilentlyContinue
        if ($cmd.Length -gt 0) {
          $serial.Write($cmd)
          Log-Write ("# host: >>> {0} at {1}" -f $cmd, (Get-Date -Format 'HH:mm:ss.fff'))
          Set-Content -LiteralPath $CmdAck -Value ("ok {0} {1}" -f $cmd, (Get-Date -Format 'HH:mm:ss.fff')) -Encoding UTF8
        }
      } catch {}
    }
    try {
      $chunk = $serial.ReadExisting()
      if ($chunk) {
        $buf += $chunk
        while ($buf.Contains("`n")) {
          $idx = $buf.IndexOf("`n")
          $line = $buf.Substring(0, $idx).TrimEnd("`r")
          $buf = $buf.Substring($idx + 1)
          if ($line.Length -gt 0) {
            Log-Write ("{0} {1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $line)
          }
        }
      }
    } catch {}
    Start-Sleep -Milliseconds 20
  }
} finally {
  try { $serial.Close() } catch {}
  Log-Write ("# host: serial daemon stop at {0}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff'))
}