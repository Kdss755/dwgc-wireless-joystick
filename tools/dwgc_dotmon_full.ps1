param(
    [string]$OutDir = 'D:\DWGC\_t\dotmon_full',
    [int]$DurationSec = 120
)
$ErrorActionPreference = 'Stop'
$adb = 'D:\QT\platform-tools\adb.exe'
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
Get-ChildItem -LiteralPath $OutDir -Filter '*.png' -ErrorAction SilentlyContinue | Remove-Item -Force
$csv = Join-Path $OutDir 'dot_log.csv'
Set-Content -LiteralPath $csv -Value 'wall,time_ms,state,green_px,red_px,ports' -Encoding ASCII
Add-Type -AssemblyName System.Drawing
$sw = [System.Diagnostics.Stopwatch]::StartNew()

function Capture-FullBytes {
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
    if ($p.ExitCode -ne 0 -or $ms.Length -lt 50000) { throw "screencap failed len=$($ms.Length)" }
    return $ms.ToArray()
}

$lastState = ''
while ($sw.Elapsed.TotalSeconds -lt $DurationSec) {
    $ports = ([System.IO.Ports.SerialPort]::GetPortNames() | Sort-Object) -join '+'
    $bytes = $null
    try { $bytes = Capture-FullBytes } catch { Start-Sleep -Milliseconds 80; continue }
    $tMs = [int64]$sw.ElapsedMilliseconds
    $wall = Get-Date -Format 'HH:mm:ss.fff'
    $ms = New-Object System.IO.MemoryStream(,$bytes)
    $img = [System.Drawing.Bitmap]::FromStream($ms)
    $g = 0; $r = 0
    $w = $img.Width; $h = $img.Height
    if ($w -ge 1100 -and $h -ge 280) {
        for ($y = 200; $y -le 290; $y += 2) {
            for ($x = 1110; $x -le 1210; $x += 2) {
                $c = $img.GetPixel($x, $y)
                if ($c.G -gt 90 -and $c.G -gt ($c.R + 25) -and $c.G -gt ($c.B + 10)) { $g++ }
                if ($c.R -gt 90 -and $c.R -gt ($c.G + 25) -and $c.R -gt ($c.B + 10)) { $r++ }
            }
        }
    }
    $img.Dispose(); $ms.Dispose()
    if ($r -ge 8 -and $r -gt $g) { $state = 'RED' }
    elseif ($g -ge 8 -and $g -gt $r) { $state = 'GREEN' }
    else { $state = 'UNKNOWN' }
    Add-Content -LiteralPath $csv -Value "$wall,$tMs,$state,$g,$r,$ports" -Encoding ASCII
    if ($state -ne $lastState) {
        $name = 'frame_{0}_{1}.png' -f $tMs, $state
        [System.IO.File]::WriteAllBytes((Join-Path $OutDir $name), $bytes)
        $lastState = $state
    }
    Start-Sleep -Milliseconds 10
}
Add-Content -LiteralPath $csv -Value "$(Get-Date -Format 'HH:mm:ss.fff'),$([int64]$sw.ElapsedMilliseconds),END,0,0," -Encoding ASCII