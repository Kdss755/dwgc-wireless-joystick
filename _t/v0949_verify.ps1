$ErrorActionPreference = 'Stop'
$log = 'D:\DWGC\_t\v0949_verify.log'
$port = New-Object System.IO.Ports.SerialPort 'COM16', 115200, 'None', 8, 'One'
$port.DtrEnable = $true
$port.RtsEnable = $false
$port.ReadTimeout = 100
$port.Encoding = [System.Text.Encoding]::UTF8
$port.NewLine = "`n"
Remove-Item -LiteralPath $log -Force -ErrorAction SilentlyContinue
$sb = New-Object System.Text.StringBuilder
function Drain([int]$ms) {
  $sw = [System.Diagnostics.Stopwatch]::StartNew()
  while ($sw.ElapsedMilliseconds -lt $ms) {
    try {
      $chunk = $port.ReadExisting()
      if ($chunk) { [void]$sb.Append($chunk) }
    } catch {}
    Start-Sleep -Milliseconds 15
  }
}
function SendCmd([string]$c, [int]$waitMs) {
  [void]$sb.Append("`n# host: >>> $c`n")
  $port.Write($c)
  Drain $waitMs
}
try {
  $port.Open()
  Drain 1500
  SendCmd 'S' 1200
  SendCmd 'P' 800
  SendCmd '2' 800
  SendCmd 'P' 800
  SendCmd 'i' 500
  SendCmd 'x' 11800
  SendCmd 'i' 400
} finally {
  try { $port.DtrEnable = $true; $port.RtsEnable = $false } catch {}
  try { $port.Close() } catch {}
  [System.IO.File]::WriteAllText($log, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))
}
"log=$log bytes=$((Get-Item $log).Length)"