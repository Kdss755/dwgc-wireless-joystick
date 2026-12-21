param([int]$Tab = 0, [int]$Tool = -1, [string]$Ip = "", [string]$Out = "D:\DWGC\_t\app_v019_tab.png")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
if (-not ("W32" -as [type])) {
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W32 {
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
$env:Path = 'D:\QT\6.10.3\mingw_64\bin;' + $env:Path
$argList = @("--tab=$Tab")
if ($Tool -ge 0) { $argList = @("--tool=$Tool") }
if ($Ip -ne "") { $argList += "--ip=$Ip" }
$exe = "D:\DWGC\android\build-desktop\appDWGC_Mobile.exe"
$so = [IO.Path]::ChangeExtension($Out, ".out.txt")
$se = [IO.Path]::ChangeExtension($Out, ".err.txt")
$p = Start-Process -FilePath $exe -ArgumentList $argList -PassThru -RedirectStandardOutput $so -RedirectStandardError $se
for ($i = 0; $i -lt 150 -and $p.MainWindowHandle -eq 0; $i++) { Start-Sleep -Milliseconds 100; $p.Refresh() }
$h = $p.MainWindowHandle
if ($h -eq 0) { throw "main window handle not found" }
[W32]::ShowWindow($h, 9) | Out-Null
[W32]::SetWindowPos($h, [IntPtr]::Zero, 10, 10, 0, 0, 0x0001 -bor 0x0004) | Out-Null
[W32]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 2200
$rc = New-Object W32+RECT
[W32]::GetClientRect($h, [ref]$rc) | Out-Null
$pt = New-Object W32+POINT
$pt.X = 0; $pt.Y = 0
[W32]::ClientToScreen($h, [ref]$pt) | Out-Null
$w = $rc.Right - $rc.Left; $hgt = $rc.Bottom - $rc.Top
$bmp = New-Object System.Drawing.Bitmap($w, $hgt)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($pt.X, $pt.Y, 0, 0, (New-Object System.Drawing.Size($w, $hgt)))
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
$p.CloseMainWindow() | Out-Null
Start-Sleep -Milliseconds 600
if (-not $p.HasExited) { $p.Kill() }
Write-Output "saved $Out  ${w}x${hgt}  err-bytes=$((Get-Item $se).Length)"