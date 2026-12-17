param(
  [int]$Seconds = 120,
  [string]$OutDir = 'D:\DWGC\_t\m32_param_20261217'
)
$adb = 'D:\QT\platform-tools\adb.exe'
$log = Join-Path $OutDir 'dot_monitor.log'
$tmp = Join-Path $env:TEMP 'dwgc_dot_mon.png'
Add-Type -AssemblyName System.Drawing
function Get-DotClass([string]$path) {
  $bmp = [System.Drawing.Bitmap]::FromFile($path)
  $g = 0; $r = 0; $n = 0
  for ($y = 205; $y -le 255; $y += 2) {
    for ($x = 1130; $x -le 1195; $x += 2) {
      $c = $bmp.GetPixel($x, $y)
      $n++
      if ($c.G -gt 50 -and $c.G -gt ($c.R + 15) -and $c.G -gt ($c.B + 8)) { $g++ }
      if ($c.R -gt 60 -and $c.R -gt ($c.G + 15) -and $c.R -gt ($c.B + 8)) { $r++ }
    }
  }
  $bmp.Dispose()
  if ($g -ge 2) { return 'GREEN' }
  if ($r -ge 2) { return 'RED' }
  return 'OTHER'
}
$prev = ''
$t0 = Get-Date
while (((Get-Date) - $t0).TotalSeconds -lt $Seconds) {
  & $adb shell screencap -p /sdcard/dwgc/dotmon.png 2>$null | Out-Null
  & $adb pull /sdcard/dwgc/dotmon.png $tmp 2>$null | Out-Null
  if (Test-Path $tmp) {
    $cls = Get-DotClass $tmp
    $now = Get-Date -Format 'HH:mm:ss.fff'
    if ($cls -ne $prev) {
      Add-Content -LiteralPath $log -Value "$now dot=$cls" -Encoding UTF8
      Copy-Item -LiteralPath $tmp -Destination (Join-Path $OutDir ("dot_{0}_{1}.png" -f $cls, (Get-Date -Format 'HHmmssfff'))) -Force
      $prev = $cls
    } else {
      Add-Content -LiteralPath $log -Value "$now dot=$cls (same)" -Encoding UTF8
    }
  }
  Start-Sleep -Milliseconds 250
}
