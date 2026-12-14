param([string]$Port="COM14", [int]$Baud=115200, [string]$Out="D:\DWGC\_t\serial_ping.txt", [int]$PingCount=30)
$sp = New-Object System.IO.Ports.SerialPort
$sp.PortName=$Port; $sp.BaudRate=$Baud
$sp.Parity=[System.IO.Ports.Parity]::None; $sp.DataBits=8; $sp.StopBits=[System.IO.Ports.StopBits]::One
$sp.DtrEnable=$false; $sp.RtsEnable=$false
$sp.Open(); Start-Sleep -Milliseconds 300
$pingOut = $Out -replace '\.txt$', '_ping.txt'
Start-Process -FilePath "C:\Windows\System32\PING.EXE" -ArgumentList @('-n', "$PingCount", '192.168.4.1') -RedirectStandardOutput $pingOut -NoNewWindow
$sb = New-Object System.Text.StringBuilder
$deadline = (Get-Date).AddSeconds($PingCount + 12)
while ((Get-Date) -lt $deadline) {
    try { $sb.Append($sp.ReadExisting()) | Out-Null } catch {}
    Start-Sleep -Milliseconds 80
}
if ($sp.IsOpen) { $sp.Close() }
$ser = $sb.ToString()
"=== SERIAL ==="
$ser
"=== PING ==="
if (Test-Path $pingOut) { Get-Content $pingOut } else { "(no ping output)" }