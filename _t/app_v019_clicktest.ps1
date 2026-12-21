param([string]$Out = "D:\DWGC\_t\app_v019_click.png")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
if (-not ("W32C" -as [type])) {
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W32C {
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
    $pt = New-Object W32C+POINT
    $pt.X = $cx; $pt.Y = $cy
    [W32C]::ClientToScreen($h, [ref]$pt) | Out-Null
    [W32C]::SetCursorPos($pt.X, $pt.Y) | Out-Null
    Start-Sleep -Milliseconds 120
    [W32C]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero)   # LEFTDOWN
    Start-Sleep -Milliseconds 90
    [W32C]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero)   # LEFTUP
    Start-Sleep -Milliseconds 700
}
function Shot-Client([IntPtr]$h, [string]$path) {
    $rc = New-Object W32C+RECT
    [W32C]::GetClientRect($h, [ref]$rc) | Out-Null
    $pt = New-Object W32C+POINT
    $pt.X = 0; $pt.Y = 0
    [W32C]::ClientToScreen($h, [ref]$pt) | Out-Null
    $w = $rc.Right - $rc.Left; $hgt = $rc.Bottom - $rc.Top
    $bmp = New-Object System.Drawing.Bitmap($w, $hgt)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($pt.X, $pt.Y, 0, 0, (New-Object System.Drawing.Size($w, $hgt)))
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
}
$env:Path = 'D:\QT\6.10.3\mingw_64\bin;' + $env:Path
$exe = "D:\DWGC\android\build-desktop\appDWGC_Mobile.exe"
$so = [IO.Path]::ChangeExtension($Out, ".out.txt")
$se = [IO.Path]::ChangeExtension($Out, ".err.txt")
$p = Start-Process -FilePath $exe -ArgumentList @("--tab=0") -PassThru -RedirectStandardOutput $so -RedirectStandardError $se
for ($i = 0; $i -lt 150 -and $p.MainWindowHandle -eq 0; $i++) { Start-Sleep -Milliseconds 100; $p.Refresh() }
$h = $p.MainWindowHandle
[W32C]::ShowWindow($h, 9) | Out-Null
[W32C]::SetWindowPos($h, [IntPtr]::Zero, 10, 10, 0, 0, 0x0001 -bor 0x0004) | Out-Null
[W32C]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 2200
# 1) 点底部「调参」页签（截图为 500 宽物理像素，页签中心约 x=200, y=1014）
Click-Client $h 200 1014
Shot-Client $h (OutSuffix $Out "_after_tab1")
# 2) 点底部「工具」页签（x=322, y=1014）
Click-Client $h 322 1014
Shot-Client $h (OutSuffix $Out "_after_tab2")
# 3) 点第一组「校准引导」卡头（x=250, y=180）展开
Click-Client $h 250 180
Shot-Client $h (OutSuffix $Out "_after_open1")
# 4) 再点一次收起
Click-Client $h 250 180
Shot-Client $h $Out
$p.CloseMainWindow() | Out-Null
Start-Sleep -Milliseconds 600
if (-not $p.HasExited) { $p.Kill() }
Write-Output "done err-bytes=$((Get-Item $se).Length)"