# 生成 0-60 mm 毫米刻度条（打印后裁下立桌面，用于 M10 定位杆顶）
param([string]$Out = 'D:\DWGC\_t\mm_strip.png')
Add-Type -AssemblyName System.Drawing
$W = 2480; $H = 700; $dpi = 300
$bmp = New-Object System.Drawing.Bitmap($W, $H)
$bmp.SetResolution($dpi, $dpi)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAlias
$g.Clear([System.Drawing.Color]::White)
$black = [System.Drawing.Brushes]::Black
$thin = New-Object System.Drawing.Pen([System.Drawing.Color]::Black, 2)
$mid  = New-Object System.Drawing.Pen([System.Drawing.Color]::Black, 5)
$fH   = New-Object System.Drawing.Font('Microsoft YaHei', 44, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fN   = New-Object System.Drawing.Font('Consolas', 34, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)

$g.DrawString('DWGC 行程刻度条 0-60 mm（打印选实际大小 100%）', $fH, $black, 60, 50)

$mm = 300.0 / 25.4          # 1 mm = 11.811 px
$x0 = 120; $y0 = 420
$g.DrawLine($mid, $x0, $y0, $x0 + 60 * $mm, $y0)
for ($i = 0; $i -le 60; $i++) {
    $x = $x0 + $i * $mm
    $len = if ($i % 10 -eq 0) { 70 } elseif ($i % 5 -eq 0) { 46 } else { 26 }
    $w = if ($i % 10 -eq 0) { $mid } else { $thin }
    $g.DrawLine($w, [float]$x, $y0, [float]$x, $y0 - $len)
    if ($i % 5 -eq 0) {
        $s = "$i"
        $sz = $g.MeasureString($s, $fN)
        $g.DrawString($s, $fN, $black, [float]($x - $sz.Width / 2), [float]($y0 + 12))
    }
}
$g.DrawString('把这条裁下、沿底边折 5 mm 立起来，杆顶尖对着刻度读位移', $fN, $black, 120, 560)
$g.Dispose()
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
Write-Output ("saved: " + $Out)
