param([string]$Out = "D:\DWGC\_t\app_v019_live.png")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
if (-not ("W32L" -as [type])) {
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W32L {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr hWnd, out RECT r);
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr hWnd, ref POINT p);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr hWnd, IntPtr after, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int cmd);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, UIntPtr extra);
}
"@
}
function OutSuffix([string]$base, [string]$s) { return [IO.Path]::Combine([IO.Path]::GetDirectoryName($base), [IO.Path]::GetFileNameWithoutExtension($base) + $s + ".png") }
function Click-Client([IntPtr]$h, [int]$cx, [int]$cy) {
    $pt = New-Object W32L+POINT
    $pt.X = $cx; $pt.Y = $cy
    [W32L]::ClientToScreen($h, [ref]$pt) | Out-Null
    [W32L]::SetCursorPos($pt.X, $pt.Y) | Out-Null
    Start-Sleep -Milliseconds 120
    [W32L]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 90
    [W32L]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 500
}
function Shot-Client([IntPtr]$h, [string]$path) {
    $rc = New-Object W32L+RECT
    [W32L]::GetClientRect($h, [ref]$rc) | Out-Null
    $pt = New-Object W32L+POINT
    $pt.X = 0; $pt.Y = 0
    [W32L]::ClientToScreen($h, [ref]$pt) | Out-Null
    $w = $rc.Right - $rc.Left; $hgt = $rc.Bottom - $rc.Top
    $bmp = New-Object System.Drawing.Bitmap($w, $hgt)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($pt.X, $pt.Y, 0, 0, (New-Object System.Drawing.Size($w, $hgt)))
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
}
$simDir = "D:\DWGC\_audit\test_app_v019"
$sim = Start-Process -FilePath "C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe" -ArgumentList @("$simDir\sim2.py") -PassThru -RedirectStandardOutput "$simDir\sim.log" -RedirectStandardError "$simDir\sim.err"
Start-Sleep -Milliseconds 800
$env:Path = 'D:\QT\6.10.3\mingw_64\bin;' + $env:Path
$env:DWGC_LOCAL_PORT = '4211'
$exe = "D:\DWGC\android\build-desktop\appDWGC_Mobile.exe"
$so = [IO.Path]::ChangeExtension($Out, ".out.txt")
$se = [IO.Path]::ChangeExtension($Out, ".err.txt")
$p = Start-Process -FilePath $exe -ArgumentList @("--tab=0", "--ip=127.0.0.1") -PassThru -RedirectStandardOutput $so -RedirectStandardError $se
for ($i = 0; $i -lt 150 -and $p.MainWindowHandle -eq 0; $i++) { Start-Sleep -Milliseconds 100; $p.Refresh() }
$h = $p.MainWindowHandle
[W32L]::ShowWindow($h, 9) | Out-Null
[W32L]::SetWindowPos($h, [IntPtr]::Zero, 10, 10, 0, 0, 0x0001 -bor 0x0004) | Out-Null
[W32L]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 2200
# 启动时已自动向 127.0.0.1 握手（模拟设备在跑），无需再点连接（再点会断开）
Start-Sleep -Milliseconds 9000
Shot-Client $h (OutSuffix $Out "_tab0")
Click-Client $h 200 1014
Start-Sleep -Milliseconds 2500
Shot-Client $h (OutSuffix $Out "_tab1")
Click-Client $h 322 1014
Start-Sleep -Milliseconds 900
Click-Client $h 250 434
Start-Sleep -Milliseconds 900
Shot-Client $h (OutSuffix $Out "_tools3")
Click-Client $h 422 1014
Start-Sleep -Milliseconds 900
Shot-Client $h (OutSuffix $Out "_log")
$p.CloseMainWindow() | Out-Null
Start-Sleep -Milliseconds 700
if (-not $p.HasExited) { $p.Kill() }
if (-not $sim.HasExited) { $sim.Kill() }
Write-Output "done err-bytes=$((Get-Item $se).Length)"