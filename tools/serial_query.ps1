param([string]$Port = "COM14", [int]$Baud = 115200, [string]$Cmd = "w", [int]$Sec = 4)
$sp = New-Object System.IO.Ports.SerialPort
$sp.PortName = $Port
$sp.BaudRate = $Baud
$sp.Parity = [System.IO.Ports.Parity]::None
$sp.DataBits = 8
$sp.StopBits = [System.IO.Ports.StopBits]::One
$sp.DtrEnable = $false
$sp.RtsEnable = $false
try {
    $sp.Open()
    Start-Sleep -Milliseconds 300
    $sp.DiscardInBuffer()
    foreach ($c in ($Cmd -split ';')) {
        if ($c.Trim()) { $sp.Write($c.Trim() + "`r`n"); Start-Sleep -Milliseconds 700 }
    }
    $sb = New-Object System.Text.StringBuilder
    $deadline = (Get-Date).AddSeconds($Sec)
    while ((Get-Date) -lt $deadline) {
        try { $sb.Append($sp.ReadExisting()) | Out-Null } catch {}
        Start-Sleep -Milliseconds 100
    }
    "=== serial $Port ==="
    $sb.ToString()
    "=== end ==="
} finally {
    if ($sp -and $sp.IsOpen) { $sp.Close() }
}