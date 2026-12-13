# M8 step response capture over serial (no pyserial dependency)
# usage: powershell -File m8_step_capture.ps1 [port] [out.csv]
param(
    [string]$Port = 'COM14',
    [string]$Out  = 'D:\DWGC\_t\w0_m8_step.csv'
)
$ErrorActionPreference = 'Stop'
$sp = [System.IO.Ports.SerialPort]::new($Port, 115200, 'None', 8, 'One')
$sp.ReadTimeout = 200
$sp.Open()
# 关键：CH343 板上 DTR→IO0、RTS→EN。打开串口时默认的真电平会把板子按进下载模式，
# 12-13 就因为这一步让板子停在 boot:0x0 (DOWNLOAD)，整段读不到任何输出。
$sp.DtrEnable = $false
$sp.RtsEnable = $false
Start-Sleep -Milliseconds 800
$sp.DiscardInBuffer()

$sp.Write('x')
$stepLines = New-Object System.Collections.Generic.List[string]
$other = New-Object System.Collections.Generic.List[string]
$t0 = Get-Date
while (((Get-Date) - $t0).TotalSeconds -lt 16) {
    $ln = $null
    try { $ln = $sp.ReadLine() } catch { }
    if (-not $ln) { continue }
    $ln = $ln.Trim()
    if ($ln.StartsWith('STEP,')) { $stepLines.Add($ln) }
    else {
        $other.Add($ln)
        if ($ln.StartsWith('# step test end')) { break }
    }
}
$sp.Close()

$sb = New-Object System.Text.StringBuilder
[void]$sb.AppendLine('el_us,raw_mv,filt_mv')
foreach ($l in $stepLines) { $p = $l.Split(','); if ($p.Count -eq 4) { [void]$sb.AppendLine("$($p[1]),$($p[2]),$($p[3])") } }
[System.IO.File]::WriteAllText($Out, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))

Write-Output ("STEP lines = " + $stepLines.Count)
Write-Output "other lines:"
$other | Select-Object -First 10 | ForEach-Object { Write-Output ("  " + $_) }
Write-Output ("saved: " + $Out)
