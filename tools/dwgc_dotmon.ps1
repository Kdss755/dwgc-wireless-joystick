param(
    [string]$OutDir = 'D:\DWGC\_t\dotmon',
    [int]$DurationSec = 45,
    [int]$StopAfterRedMs = 0
)
$ErrorActionPreference = 'Stop'
$adb = 'D:\QT\platform-tools\adb.exe'
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
Get-ChildItem -LiteralPath $OutDir -Filter 'frame_*.png' -ErrorAction SilentlyContinue | Remove-Item -Force
$csv = Join-Path $OutDir 'dot_log.csv'
Set-Content -LiteralPath $csv -Value 'time_ms,state,green_px,red_px' -Encoding ASCII
Add-Type -AssemblyName System.Drawing

function Capture-Bytes {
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
    if ($p.ExitCode -ne 0 -or $ms.Length -lt 1000) { throw "screencap failed len=$($ms.Length)" }
    return $ms.ToArray()
}

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$lastState = ''
$redAt = -1
$n = 0
while ($sw.Elapsed.TotalSeconds -lt $DurationSec) {
    $bytes = $null
    try { $bytes = Capture-Bytes } catch { Start-Sleep -Milliseconds 150; continue }
    $tMs = [int64]$sw.ElapsedMilliseconds
    $ms = New-Object System.IO.MemoryStream(,$bytes)
    $img = [System.Drawing.Bitmap]::FromStream($ms)
    $g = 0; $r = 0
    for ($y = 140; $y -lt 340; $y += 2) {
        for ($x = 1080; $x -lt 1210; $x += 2) {
            $c = $img.GetPixel($x, $y)
            if ($c.G -gt 140 -and $c.R -lt 100 -and $c.B -lt 160) { $g++ }
            if ($c.R -gt 140 -and $c.G -lt 110 -and $c.B -lt 120) { $r++ }
        }
    }
    $img.Dispose(); $ms.Dispose()
    if ($r -ge 5 -and $r -gt $g) { $state = 'RED' }
    elseif ($g -ge 5 -and $g -gt $r) { $state = 'GREEN' }
    else { $state = 'UNKNOWN' }
    Add-Content -LiteralPath $csv -Value "$tMs,$state,$g,$r" -Encoding ASCII
    if ($state -ne $lastState) {
        $name = 'frame_{0}_{1}.png' -f $tMs, $state
        [System.IO.File]::WriteAllBytes((Join-Path $OutDir $name), $bytes)
        if ($state -eq 'RED' -and $redAt -lt 0) { $redAt = $tMs }
        $lastState = $state
    }
    $n++
    if ($StopAfterRedMs -gt 0 -and $redAt -ge 0 -and ($tMs - $redAt) -ge $StopAfterRedMs) { break }
    Start-Sleep -Milliseconds 60
}
Add-Content -LiteralPath $csv -Value "$([int64]$sw.ElapsedMilliseconds),END,0,0" -Encoding ASCII