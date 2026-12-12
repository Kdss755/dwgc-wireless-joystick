param([string]$Port='COM16', [int]$TotalSec=1500, [string]$Out='D:\DWGC\_t\serial_t3_idle_20261212b.log', [string]$Cmds='q')
function Stamp { Get-Date -Format 'HH:mm:ss' }
function WriteLog([string]$s) {
  # 每次追加一行并立即落盘，进程被杀也留得住
  [System.IO.File]::AppendAllText($script:Out, $s + "`r`n", [System.Text.Encoding]::UTF8)
}
$script:Out = $Out
Set-Content -LiteralPath $Out -Value '' -Encoding UTF8

function Open-Port {
  $sp = New-Object System.IO.Ports.SerialPort($Port,115200,'None',8,'One')
  $sp.ReadTimeout = 500
  $sp.DtrEnable = $false; $sp.RtsEnable = $false
  $sp.Open()
  Start-Sleep -Milliseconds 300
  $sp.DtrEnable = $true
  return $sp
}

$sp = $null
try {
  $sp = Open-Port
  WriteLog ("#LOG {0} opened" -f (Stamp))
  Start-Sleep -Milliseconds 300
  # 只发指定命令：烧录后 idle 默认就是开的，千万不要再发 s（那是切换命令，会把待机关掉）
  foreach ($c in $Cmds.ToCharArray()) { $sp.Write([string]$c); Start-Sleep -Milliseconds 250 }
  WriteLog ("#LOG {0} sent [{1}], start idle timer" -f (Stamp), $Cmds)
} catch {
  WriteLog ("#LOG open fail: {0}" -f $_.Exception.Message)
  exit 1
}

$t0 = Get-Date
while (((Get-Date) - $t0).TotalSeconds -lt $TotalSec) {
  if ($null -eq $sp) {
    try {
      $sp = Open-Port
      WriteLog ("#LOG {0} port re-opened (wake?)" -f (Stamp))
    } catch {
      Start-Sleep -Milliseconds 1500
      continue
    }
  }
  try {
    $line = $sp.ReadLine()
    if ($line) { WriteLog ("{0} {1}" -f (Stamp), $line.TrimEnd()) }
  } catch [System.TimeoutException] {
    # 正常：这段时间没有输出
  } catch {
    WriteLog ("#LOG {0} port lost: {1}" -f (Stamp), $_.Exception.Message)
    try { $sp.Close() } catch { }
    $sp = $null
    Start-Sleep -Milliseconds 1000
  }
}
WriteLog ("#LOG {0} end" -f (Stamp))
try { $sp.Close() } catch { }
