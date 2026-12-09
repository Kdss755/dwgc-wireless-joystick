# 满量程扫描抓取：70 秒，边收边写盘
$err = 'D:\DWGC\_t\sweep_capture.err.txt'
try {
  $p = Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match 'sscom' }
  if ($p) { $p | Stop-Process -Force; Start-Sleep -Seconds 2 }

  $sp = New-Object System.IO.Ports.SerialPort('COM14',115200,'None',8,'One')
  $sp.ReadTimeout = 300
  $sp.Open()

  $chunk = New-Object byte[] 4096
  function DrainSec($sec) {
    $ms = New-Object System.IO.MemoryStream
    $sw = [Diagnostics.Stopwatch]::StartNew()
    while ($sw.Elapsed.TotalSeconds -lt $sec) {
      if ($script:sp.BytesToRead -gt 0) { $n=$script:sp.Read($script:chunk,0,$script:chunk.Length); $ms.Write($script:chunk,0,$n) } else { Start-Sleep -Milliseconds 12 }
    }
    return [System.Text.Encoding]::UTF8.GetString($ms.ToArray())
  }
  $script:sp = $sp; $script:chunk = $chunk

  DrainSec 0.5 | Out-Null
  # 确保待机关闭：发一次 s，若回 on 再发一次
  $sp.Write('s')
  Start-Sleep -Milliseconds 200
  $r = DrainSec 0.9
  $idle1 = ($r -split "`r?`n" | Where-Object { $_ -match '# idle' }) -join '|'
  if ($r -match '# idle: on') {
    $sp.Write('s'); Start-Sleep -Milliseconds 200; $r2 = DrainSec 0.9
    $idle1 += ' => ' + (($r2 -split "`r?`n" | Where-Object { $_ -match '# idle' }) -join '|')
  }
  Set-Content -LiteralPath 'D:\DWGC\_t\sweep_idle.txt' -Value $idle1 -Encoding UTF8

  $sw = New-Object System.IO.StreamWriter('D:\DWGC\_t\sweep_full.log', $false)
  $sw.AutoFlush = $true
  $clock = [Diagnostics.Stopwatch]::StartNew()
  while ($clock.Elapsed.TotalSeconds -lt 90) {
    if ($sp.BytesToRead -gt 0) {
      $n = $sp.Read($chunk,0,$chunk.Length)
      $sw.Write([System.Text.Encoding]::UTF8.GetString($chunk,0,$n))
    } else { Start-Sleep -Milliseconds 10 }
  }
  $sw.Close()
  $sp.Close()
  'OK' | Set-Content -LiteralPath 'D:\DWGC\_t\sweep_done.txt' -Encoding UTF8
} catch {
  $_ | Out-File -LiteralPath $err -Encoding UTF8
}
