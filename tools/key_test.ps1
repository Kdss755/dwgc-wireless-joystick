param([string]$Port='', [int]$Sec=80)
$ErrorActionPreference = 'Stop'
if (-not $Port) {
  $cand = @()
  Get-CimInstance Win32_PnPEntity | Where-Object { $_.Name -match 'COM\d+' -and $_.Status -eq 'OK' } | ForEach-Object {
    if ($_.Name -match '\((COM\d+)\)') {
      $c = $Matches[1]
      if ([System.IO.Ports.SerialPort]::GetPortNames() -contains $c) {
        $cand += [pscustomobject]@{ Port = $c; Name = $_.Name }
      }
    }
  }
  $native = $cand | Where-Object { $_.Name -notmatch 'CH343' } | Select-Object -First 1
  if (-not $native) { $native = $cand | Select-Object -First 1 }
  if (-not $native) { Write-Host '没找到串口，检查 USB 线' -ForegroundColor Red; exit 1 }
  $Port = $native.Port
}
Write-Host "串口: $Port" -ForegroundColor Cyan

$stamp = Get-Date -Format 'yyyyMMdd_HHmm'
$out = "D:\DWGC\_t\serial_m11_key_$stamp.log"
$sp = New-Object System.IO.Ports.SerialPort($Port,115200,'None',8,'One')
$sp.ReadTimeout = 300
$sp.DtrEnable = $false; $sp.RtsEnable = $false
$sp.Open(); Start-Sleep -Milliseconds 300; $sp.DtrEnable = $true
Start-Sleep -Milliseconds 400
$sp.Write("s"); Start-Sleep -Milliseconds 200
$sp.Write("q"); Start-Sleep -Milliseconds 200
$sp.Write("k")

$all = New-Object System.Collections.Generic.List[string]
$echoEnd = (Get-Date).AddSeconds(3)
while ((Get-Date) -lt $echoEnd) { try { $l = $sp.ReadLine(); if ($l) { $all.Add($l.TrimEnd()) } } catch { } }
$all | Where-Object { $_ -match 'idle:|csv=|keylog=' } | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }

$txs = @()
foreach ($h in ($all | Where-Object { $_ -match '^# hz=' })) { if ($h -match 'tx=(\d+)') { $txs += [int]$Matches[1] } }
$tx = if ($txs.Count) { ($txs | Measure-Object -Average).Average } else { 0 }
if ($tx -lt 50) {
  Write-Host "没有客户端连着 DWGC-AP（tx=$tx，应为 100）。先把电脑或手机连上 DWGC-AP。" -ForegroundColor Red
  $sp.DtrEnable = $false; $sp.Close(); exit 2
}
Write-Host "客户端在线（tx=$tx），开始采集 $Sec 秒" -ForegroundColor Green
Write-Host "现在开始按：A / B / C 轮流，每个 10 次，按下停 0.2 s、松开停 0.2 s" -ForegroundColor Yellow

$end = (Get-Date).AddSeconds($Sec)
$tick = (Get-Date).AddSeconds(10)
while ((Get-Date) -lt $end) {
  try { $l = $sp.ReadLine(); if ($l) { $all.Add($l.TrimEnd()) } } catch { }
  if ((Get-Date) -gt $tick) { $left = [int]($end - (Get-Date)).TotalSeconds; Write-Host "  还剩 $left s" -ForegroundColor DarkGray; $tick = (Get-Date).AddSeconds(10) }
}
$sp.DtrEnable = $false; $sp.Close()
Set-Content -LiteralPath $out -Value $all -Encoding UTF8

$ev = @()
foreach ($l in $all) { if ($l -match '^# key=([\d.]+) ms') { $ev += [double]$Matches[1] } }
$hz = @($all | Where-Object { $_ -match '^# hz=' })
Write-Host ""
Write-Host ("统计窗 {0} 个，按键事件 {1} 次" -f $hz.Count, $ev.Count)
if ($ev.Count) {
  $s = $ev | Sort-Object
  $n = $s.Count
  $i50 = [int][math]::Min($n-1, [math]::Floor(0.50*$n))
  $i95 = [int][math]::Min($n-1, [math]::Floor(0.95*$n))
  $avg = ($ev | Measure-Object -Average).Average
  $over20 = @($ev | Where-Object { $_ -gt 20 }).Count
  Write-Host ("平均 {0:N2} ms   P50 {1} ms   P95 {2} ms   最大 {3} ms   >20 ms 有 {4} 次" -f $avg, $s[$i50], $s[$i95], $s[$n-1], $over20)
  if ($s[$n-1] -le 20) { Write-Host "M11 判据 ≤20 ms：达标" -ForegroundColor Green }
  else { Write-Host "M11 判据 ≤20 ms：未达（最大值超）" -ForegroundColor Red }
} else {
  Write-Host "一次按键都没记到：确认 keylog 是否 on、按的是不是 A/B/C" -ForegroundColor Yellow
}
Write-Host "日志: $out" -ForegroundColor Cyan
