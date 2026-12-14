# M21 power-cycle capture
# Watches COM14, survives port disappearance (cable unplugged), logs per-boot
#   NVS line, CENTER line, and boot counter.
# Stop by creating D:\DWGC\_t\m21_stop.txt, or after 45 minutes.

$ErrorActionPreference = 'SilentlyContinue'
$out  = 'D:\DWGC\_t\m21_power_cycles.csv'
$stop = 'D:\DWGC\_t\m21_stop.txt'

if (Test-Path $stop) { Remove-Item $stop -Force }
"cycle,event,time,detail" | Set-Content -LiteralPath $out -Encoding UTF8

$cycle = 0
$deadline = (Get-Date).AddMinutes(45)

while ((Get-Date) -lt $deadline) {
    if (Test-Path $stop) { break }

    $sp = New-Object System.IO.Ports.SerialPort
    $sp.PortName = 'COM14'
    $sp.BaudRate = 115200
    $sp.Parity   = [System.IO.Ports.Parity]::None
    $sp.DataBits = 8
    $sp.StopBits = [System.IO.Ports.StopBits]::One
    $sp.ReadTimeout  = 100
    $sp.WriteTimeout = 500
    $sp.DtrEnable = $false
    $sp.RtsEnable = $false

    $opened = $false
    try { $sp.Open(); $opened = $true } catch { $opened = $false }
    if (-not $opened) {
        Start-Sleep -Milliseconds 200
        continue
    }

    $buf = ''
    while ($sp.IsOpen) {
        $chunk = ''
        try { $chunk = $sp.ReadExisting() } catch { break }
        if ($chunk) {
            $buf += $chunk
            while ($buf.Contains("`n")) {
                $i = $buf.IndexOf("`n")
                $line = $buf.Substring(0, $i).TrimEnd("`r")
                $buf = $buf.Substring($i + 1)
                if ($line.Length -eq 0) { continue }

                if ($line -like 'ESP-ROM:*') {
                    $cycle++
                    $t = Get-Date -Format 'HH:mm:ss.fff'
                    Add-Content -LiteralPath $out -Value ("$cycle,BOOT,$t,rom") -Encoding UTF8
                }
                elseif ($line -like '*nvs: stored params loaded*') {
                    $t = Get-Date -Format 'HH:mm:ss.fff'
                    $d = $line -replace ',', ';'
                    Add-Content -LiteralPath $out -Value ("$cycle,NVS,$t,$d") -Encoding UTF8
                }
                elseif ($line -like '# center L=*') {
                    $t = Get-Date -Format 'HH:mm:ss.fff'
                    $d = $line -replace ',', ';'
                    Add-Content -LiteralPath $out -Value ("$cycle,CENTER,$t,$d") -Encoding UTF8
                }
                elseif ($line -like '# DWGC joystick v*') {
                    $t = Get-Date -Format 'HH:mm:ss.fff'
                    $d = $line -replace ',', ';'
                    Add-Content -LiteralPath $out -Value ("$cycle,VER,$t,$d") -Encoding UTF8
                }
            }
        }
        else {
            Start-Sleep -Milliseconds 15
        }
    }

    try { $sp.Close() } catch { }
    $sp.Dispose()
    $sp = $null
    Start-Sleep -Milliseconds 200
}

"cycle,event,time,detail" | Out-Null
Add-Content -LiteralPath $out -Value "0,END,$(Get-Date -Format 'HH:mm:ss'),stop" -Encoding UTF8