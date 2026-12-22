# DWGC App v0.1.10 扳机双向条回归：桌面构建 + 本机模拟设备，逐个扳机值截图
# 兼容 Windows PowerShell 5.1 / PowerShell 7
param([string]$OutDir = "D:\DWGC\_t\app_v0110_trig")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
if (-not ("W32T" -as [type])) {
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W32T {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr hWnd, out RECT r);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr hWnd, ref POINT p);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr hWnd, IntPtr after, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int cmd);
}
"@
}
function Shot-Client([IntPtr]$h, [string]$path) {
    $rc = New-Object W32T+RECT
    [W32T]::GetClientRect($h, [ref]$rc) | Out-Null
    $pt = New-Object W32T+POINT
    $pt.X = 0; $pt.Y = 0
    [W32T]::ClientToScreen($h, [ref]$pt) | Out-Null
    $w = $rc.Right - $rc.Left; $hgt = $rc.Bottom - $rc.Top
    $bmp = New-Object System.Drawing.Bitmap($w, $hgt)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($pt.X, $pt.Y, 0, 0, (New-Object System.Drawing.Size($w, $hgt)))
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
}
if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Path $OutDir | Out-Null }
$simDir = "D:\DWGC\_audit\test_app_v0110"
$valFile = "$simDir\trig_value.txt"
'0' | Out-File $valFile -Encoding ascii -NoNewline
$py = "C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe"
$sim = Start-Process -FilePath $py -ArgumentList @("$simDir\sim_trig.py") -PassThru -RedirectStandardOutput "$simDir\sim.log" -RedirectStandardError "$simDir\sim.err"
Start-Sleep -Milliseconds 900
$env:Path = 'D:\QT\6.10.3\mingw_64\bin;' + $env:Path
$env:DWGC_LOCAL_PORT = '4211'
$exe = "D:\DWGC\android\build-desktop\appDWGC_Mobile.exe"
$so = "$OutDir\app.out.txt"; $se = "$OutDir\app.err.txt"
$p = Start-Process -FilePath $exe -ArgumentList @("--tab=0", "--ip=127.0.0.1") -PassThru -RedirectStandardOutput $so -RedirectStandardError $se
for ($i = 0; $i -lt 150 -and $p.MainWindowHandle -eq 0; $i++) { Start-Sleep -Milliseconds 100; $p.Refresh() }
$h = $p.MainWindowHandle
if ($h -eq 0) { throw "main window handle not found" }
[W32T]::ShowWindow($h, 9) | Out-Null
[W32T]::SetWindowPos($h, [IntPtr]::Zero, 10, 10, 0, 0, 0x0001 -bor 0x0004) | Out-Null
[W32T]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 3500
foreach ($v in @(0, 250, 500, 750, 1000, -500, -1000, 1200, -1200)) {
    "$v" | Out-File $valFile -Encoding ascii -NoNewline
    Start-Sleep -Milliseconds 500
    Shot-Client $h (Join-Path $OutDir ("trig_{0}.png" -f $v))
}
$p.CloseMainWindow() | Out-Null
Start-Sleep -Milliseconds 700
if (-not $p.HasExited) { $p.Kill() }
if (-not $sim.HasExited) { $sim.Kill() }
Write-Output "done shots in $OutDir  err-bytes=$((Get-Item $se).Length)"