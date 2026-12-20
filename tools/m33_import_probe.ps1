# m33_import_probe.ps1 -- M33 blank-board restore probe (ASCII only)
#
# Flow: reset board -> capture boot log -> on "# onenet: ok" push the saved
#       archive through OneNET open API -> keep recording through import + reboot.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File D:\DWGC\tools\m33_import_probe.ps1
#   optional: -Hex <184hex> -HexFile <path> -Port COM14 -Wait 70

param(
  [string]$Hex = "",
  [string]$HexFile = "D:\DWGC\_t\m33_archive_A.txt",
  [string]$Port = "COM14",
  [int]$Wait = 70
)

$ErrorActionPreference = "Continue"

if (-not $Hex) {
  if (Test-Path $HexFile) {
    $Hex = (Get-Content $HexFile -Raw).Trim()
    Write-Host "hex loaded from $HexFile"
  } else {
    Write-Host "no -Hex given and $HexFile not found"
    exit 1
  }
}

$hexClean = ($Hex -replace "\s", "").ToLower()
if ($hexClean.Length -ne 184) {
  Write-Host "hex length $($hexClean.Length) != 184"
  exit 1
}

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$logPath = "D:\DWGC\_t\m33_import_$stamp.log"
$token = (Get-Content "D:\DWGC\_t\onenet_token.txt" -Raw).Trim()
$apiUrl = "https://iot-api.heclouds.com/thingmodel/set-device-property"

$sp = New-Object System.IO.Ports.SerialPort
$sp.PortName = $Port
$sp.BaudRate = 115200
$sp.DtrEnable = $false
$sp.RtsEnable = $false
$sp.ReadTimeout = 200
try { $sp.Open() } catch {
  Write-Host "open $Port failed: $($_.Exception.Message)"
  exit 1
}

$script:t0 = Get-Date
$script:lines = New-Object System.Collections.Generic.List[string]

function Log([string]$s) {
  $ms = [int]((Get-Date) - $script:t0).TotalMilliseconds
  $line = "[{0,7} ms] {1}" -f $ms, $s
  $script:lines.Add($line)
  Write-Host $line
}

$sp.RtsEnable = $true
Start-Sleep -Milliseconds 120
$sp.RtsEnable = $false
Log "# --- reset pulse sent, waiting for boot ---"

$pushed = $false
$pushResult = ""
$deadline = (Get-Date).AddSeconds($Wait)
$buf = ""

while ((Get-Date) -lt $deadline) {
  $chunk = ""
  try { $chunk = $sp.ReadExisting() } catch { $chunk = "" }
  if ($chunk) {
    $buf += $chunk
    while ($buf.Contains("`n")) {
      $i = $buf.IndexOf("`n")
      $line = $buf.Substring(0, $i).TrimEnd("`r")
      $buf = $buf.Substring($i + 1)
      if ($line.Length -gt 0) {
        Log $line
        if (-not $pushed -and $line -match "# onenet: ok") {
          $pushed = $true
          $body = '{"product_id":"REDACTED_PID","device_name":"DWGC-01","params":{"cfg_archive":"' + $hexClean + '"}}'
          try {
            $cli = New-Object System.Net.Http.HttpClient
            $cli.Timeout = [TimeSpan]::FromSeconds(20)
            [void]$cli.DefaultRequestHeaders.TryAddWithoutValidation("authorization", $token)
            $content = New-Object System.Net.Http.StringContent($body, [System.Text.Encoding]::UTF8, "application/json")
            $resp = $cli.PostAsync($apiUrl, $content).Result
            $pushResult = $resp.Content.ReadAsStringAsync().Result
          } catch {
            $pushResult = "push exception: " + $_.Exception.Message
          }
          Log "# --- pushed cfg_archive: $pushResult ---"
        }
      }
    }
  }
  Start-Sleep -Milliseconds 50
}

$sp.Close()
$script:lines | Set-Content -Path $logPath -Encoding UTF8

Write-Host ""
Write-Host "=== summary ==="
foreach ($l in $script:lines) {
  if ($l -match "no local archive") { Write-Host "blank board  : $l" }
  if ($l -match "onenet: ok") { Write-Host "mqtt online  : $l" }
  if ($l -match "pushed cfg_archive") { Write-Host "push result  : $l" }
  if ($l -match "rx .*property/set") { Write-Host "set received : $l" }
  if ($l -match "imported ->") { Write-Host "nvs write    : $l" }
  if ($l -match "import done") { Write-Host "import       : $l" }
  if ($l -match "stored params loaded") { Write-Host "restored     : $l" }
}
Write-Host "log saved to $logPath"