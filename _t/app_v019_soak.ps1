# v0.1.9 长跑稳定性检查：桌面构建 + 本机模拟设备（sim2.py），期间周期性点击页签/手风琴
# 记录 stderr 中 DWGC_STATE 翻转、RTT、进程 CPU 时间
param([int]$Seconds = 150)
$ErrorActionPreference = 'Continue'
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W32S {
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X; public int Y; }
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr hWnd, ref POINT p);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int cmd);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, UIntPtr extra);
}
"@
function Click-Client([IntPtr]$h, [int]$cx, [int]$cy) {
    $pt = New-Object W32S+POINT
    $pt.X = $cx; $pt.Y = $cy
    [W32S]::ClientToScreen($h, [ref]$pt) | Out-Null
    [W32S]::SetCursorPos($pt.X, $pt.Y) | Out-Null
    Start-Sleep -Milliseconds 120
    [W32S]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 90
    [W32S]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 350
}
$t = 'D:\DWGC\_t'
$simDir = 'D:\DWGC\_audit\test_app_v019'
$soakDir = Join-Path $t 'soak_v019'
New-Item -ItemType Directory -Force -Path $soakDir | Out-Null
$simLog = Join-Path $soakDir 'sim.log'; $simErr = Join-Path $soakDir 'sim.err'
$outLog = Join-Path $soakDir 'app.out.txt'; $errLog = Join-Path $soakDir 'app.err.txt'
foreach ($f in @($simLog, $simErr, $outLog, $errLog)) { if (Test-Path $f) { Remove-Item $f -Force } }

$sim = Start-Process -FilePath 'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @("$simDir\sim2.py") -PassThru -RedirectStandardOutput $simLog -RedirectStandardError $simErr
Start-Sleep -Milliseconds 800
$env:Path = 'D:\QT\6.10.3\mingw_64\bin;' + $env:Path
$env:DWGC_LOCAL_PORT = '4211'
$exe = 'D:\DWGC\android\build-desktop\appDWGC_Mobile.exe'
$p = Start-Process -FilePath $exe -ArgumentList @('--tab=0', '--ip=127.0.0.1') -PassThru -RedirectStandardOutput $outLog -RedirectStandardError $errLog
for ($i = 0; $i -lt 150 -and $p.MainWindowHandle -eq 0; $i++) { Start-Sleep -Milliseconds 100; $p.Refresh() }
$h = $p.MainWindowHandle
[W32S]::ShowWindow($h, 9) | Out-Null
[W32S]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 2500

$t0 = Get-Date
$sw = [Diagnostics.Stopwatch]::StartNew()
$clicks = 0
$seq = @(
  @(80, 1014), @(200, 1014), @(322, 1014), @(322, 268), @(322, 338), @(322, 268), @(422, 1014), @(80, 1014)
)
$idx = 0
$samples = @()
while ($sw.Elapsed.TotalSeconds -lt $Seconds) {
  Start-Sleep -Milliseconds 6000
  $pt = $seq[$idx % $seq.Count]; $idx++
  Click-Client $h $pt[0] $pt[1]
  $clicks++
  $p.Refresh()
  if ($p.HasExited) { $samples += "EXITED at $([int]$sw.Elapsed.TotalSeconds)s"; break }
}
$p.Refresh()
$cpu1 = $null; if (-not $p.HasExited) { $cpu1 = $p.TotalProcessorTime.TotalSeconds }
$proc = Get-Process -Id $p.Id -ErrorAction SilentlyContinue

if (-not $p.HasExited) { $p.CloseMainWindow() | Out-Null; Start-Sleep -Milliseconds 800; if (-not $p.HasExited) { $p.Kill() } }
if (-not $sim.HasExited) { $sim.Kill() }

$err = ''
if (Test-Path $errLog) { $err = Get-Content $errLog -Raw }
$green = ([regex]::Matches($err, 'DWGC_STATE GREEN')).Count
$red = ([regex]::Matches($err, 'DWGC_STATE RED')).Count
Write-Output ("soak seconds=$Seconds clicks=$clicks  GREEN=$green RED=$red  cpu_total_s=$cpu1 (per-second=" + [Math]::Round(($cpu1 / $Seconds), 3) + ")  stderr_bytes=" + (Get-Item $errLog).Length)
Write-Output ('--- DWGC_STATE lines:')
Select-String -Path $errLog -Pattern 'DWGC_STATE' | ForEach-Object { $_.Line }
Write-Output '--- other stderr lines (first 20):'
Get-Content $errLog | Where-Object { $_ -notmatch 'DWGC_STATE' } | Select-Object -First 20
Write-Output ('--- sim.log lines: ' + (Get-Content $simLog -ErrorAction SilentlyContinue).Count)
Get-Content $simErr -ErrorAction SilentlyContinue | Select-Object -First 10