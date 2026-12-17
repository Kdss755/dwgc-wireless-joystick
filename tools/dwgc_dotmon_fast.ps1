param(
    [string]$OutDir = 'D:\DWGC\_t\dotmon_fast',
    [int]$DurationSec = 90
)
$ErrorActionPreference = 'Stop'
$adb = 'D:\QT\platform-tools\adb.exe'
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
Get-ChildItem -LiteralPath $OutDir -Filter '*.png' -ErrorAction SilentlyContinue | Remove-Item -Force
$csv = Join-Path $OutDir 'dot_log.csv'
Set-Content -LiteralPath $csv -Value 'wall,time_ms,state,green_px,red_px,ports' -Encoding ASCII
Add-Type -AssemblyName System.Drawing
$t0 = Get-Date
$sw = [System.Diagnostics.Stopwatch]::StartNew()

function Capture-SmallBytes {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $adb
    $psi.Arguments = 'exec-out screencap -p'
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.CreateNoWindow = $true
    $p = [System.Diagnostics.Process]::Start($psi)
    $ms = New-Object System.IO.MemoryStream
    $p.StandardOutput.BaseStream.CopyTo($ms)
    $p.WaitForExit()
    if ($p.ExitCode -ne 0 -or $ms.Length -lt 500) { throw "screencap failed len=$($ms.Length)" }
    return $ms.ToArray()
}

$lastState = ''
$lastPorts = ''
$redSeen = $false
while ($sw.Elapsed.TotalSeconds -lt $DurationSec) {
    $ports = ([System.IO.Ports.SerialPort]::GetPortNames() | Sort-Object) -join '+'
    if ($ports -ne $lastPorts) {
        Add-Content -LiteralPath (Join-Path $OutDir 'ports.log') -Value ("{0} ports={1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $ports) -Encoding ASCII
        $lastPorts = $ports
    }
    $bytes = $null
    try { $bytes = Capture-SmallBytes } catch { Start-Sleep -Milliseconds 80; continue }
    $tMs = [int64]$sw.ElapsedMilliseconds
    $wall = Get-Date -Format 'HH:mm:ss.fff'
    $ms = New-Object System.IO.MemoryStream(,$bytes)
    $img = [System.Drawing.Bitmap]::FromStream($ms)
    $g = 0; $r = 0
    $w = $img.Width; $h = $img.Height
    $y0 = [Math]::Max(0, [int]($h * 0.05)); $y1 = [Math]::Min($h - 1, [int]($h * 0.11))
    $x0 = [Math]::Max(0, [int]($w * 0.80)); $x1 = $w - 1
    for ($y = $y0; $y -le $y1; $y++) {
        for ($x = $x0; $x -le $x1; $x++) {
            $c = $img.GetPixel($x, $y)
            if ($c.G -gt 140 -and $c.R -lt 100 -and $c.B -lt 160) { $g++ }
            if ($c.R -gt 140 -and $c.G -lt 110 -and $c.B -lt 120) { $r++ }
        }
    }
    $img.Dispose(); $ms.Dispose()
    if ($r -ge 5 -and $r -gt $g) { $state = 'RED' }
    elseif ($g -ge 5 -and $g -gt $r) { $state = 'GREEN' }
    else { $state = 'UNKNOWN' }
    Add-Content -LiteralPath $csv -Value "$wall,$tMs,$state,$g,$r,$ports" -Encoding ASCII
    if ($state -ne $lastState) {
        $name = 'frame_{0}_{1}.png' -f $tMs, $state
        [System.IO.File]::WriteAllBytes((Join-Path $OutDir $name), $bytes)
        $lastState = $state
    }
    if ($state -eq 'RED' -and -not $redSeen) {
        $redSeen = $true
        Add-Content -LiteralPath $csv -Value "$(Get-Date -Format 'HH:mm:ss.fff'),$([int64]$sw.ElapsedMilliseconds),RED_FIRST,$g,$r,$ports" -Encoding ASCII
        # Restore native resolution to capture the full App screen (log text + red dot) while still unplugged.
        & $adb shell wm size reset | Out-Null
        & $adb shell wm density reset | Out-Null
        Start-Sleep -Milliseconds 450
        & $adb shell screencap -p /sdcard/dwgc/redfull.png | Out-Null
        & $adb pull /sdcard/dwgc/redfull.png (Join-Path $OutDir 'red_full.png') | Out-Null
        Add-Content -LiteralPath $csv -Value "$(Get-Date -Format 'HH:mm:ss.fff'),$([int64]$sw.ElapsedMilliseconds),RED_FULL_SAVED,$g,$r,$ports" -Encoding ASCII
        break
    }
    Start-Sleep -Milliseconds 15
}
Add-Content -LiteralPath $csv -Value "$(Get-Date -Format 'HH:mm:ss.fff'),$([int64]$sw.ElapsedMilliseconds),END,0,0,$lastPorts" -Encoding ASCII