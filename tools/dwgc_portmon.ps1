param(
    [string]$OutLog = 'D:\DWGC\_t\dotmon_full\ports.log',
    [int]$DurationSec = 120
)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $OutLog) | Out-Null
Set-Content -LiteralPath $OutLog -Value '' -Encoding ASCII
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$last = ''
while ($sw.Elapsed.TotalSeconds -lt $DurationSec) {
    $ports = ([System.IO.Ports.SerialPort]::GetPortNames() | Sort-Object) -join '+'
    if ($ports -ne $last) {
        Add-Content -LiteralPath $OutLog -Value ("{0},{1},{2}" -f (Get-Date -Format 'HH:mm:ss.fff'), $sw.ElapsedMilliseconds, $ports) -Encoding ASCII
        $last = $ports
    }
    Start-Sleep -Milliseconds 20
}
Add-Content -LiteralPath $OutLog -Value ("{0},{1},END" -f (Get-Date -Format 'HH:mm:ss.fff'), $sw.ElapsedMilliseconds) -Encoding ASCII