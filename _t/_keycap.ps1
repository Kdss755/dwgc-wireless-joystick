param([string]$Port='COM16', [int]$Sec=80, [string]$Out='D:\DWGC\_t\serial_m11_key_20261212_1730.log')
$sp = New-Object System.IO.Ports.SerialPort($Port,115200,'None',8,'One')
$sp.ReadTimeout = 300
$sp.DtrEnable = $false
$sp.RtsEnable = $false
$sp.Open()
Start-Sleep -Milliseconds 300
$sp.DtrEnable = $true
Start-Sleep -Milliseconds 400
$sp.Write("s`r`n")
Start-Sleep -Milliseconds 250
$sp.Write("q`r`n")
$all = New-Object System.Collections.Generic.List[string]
$echoEnd = (Get-Date).AddSeconds(3)
while ((Get-Date) -lt $echoEnd) {
  try { $l = $sp.ReadLine(); if ($l) { $all.Add($l.TrimEnd()) } } catch { }
}
$all | Where-Object { $_ -match 'idle|standby|csv=' } | ForEach-Object { Write-Output "ECHO: $_" }
$end = (Get-Date).AddSeconds($Sec)
while ((Get-Date) -lt $end) {
  try { $l = $sp.ReadLine(); if ($l) { $all.Add($l.TrimEnd()) } } catch { }
}
$sp.DtrEnable = $false
$sp.Close()
Set-Content -LiteralPath $Out -Value $all -Encoding UTF8
$hz = @($all | Where-Object { $_ -match '^# hz=' })
$tot = 0; $wsum = 0.0; $maxAll = 0; $windowsWithKey = 0
foreach ($h in $hz) {
  if ($h -match 'key_n=(\d+) key_avg_us=(\d+) key_max_us=(\d+)') {
    $kn=[int]$Matches[1]; $ka=[int]$Matches[2]; $km=[int]$Matches[3]
    if ($kn -gt 0) { $windowsWithKey++; $tot += $kn; $wsum += [double]$ka*$kn }
    if ($km -gt $maxAll) { $maxAll = $km }
  }
}
Write-Output ("hz窗口={0} 含按键窗口={1} 按键次数={2}" -f $hz.Count, $windowsWithKey, $tot)
if ($tot -gt 0) { Write-Output ("加权平均={0} us   窗口最大 max={1} us ({2:N1} ms)" -f [int]($wsum/$tot), $maxAll, ($maxAll/1000.0)) }
Write-Output "saved: $Out"
