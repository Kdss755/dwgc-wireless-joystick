# 生成「行程百分弧规」：0-90 度的纸面弧，标成 0/25/50/75/100% 行程
# 用法：打印 A4、实际大小 100%；立起来，圆心对准转轴，转动纸面让 0% 射线贴松手杆身、100% 射线贴压到底杆身
param([string]$Out = 'D:\DWGC\_t\arc_jig.png')
Add-Type -AssemblyName System.Drawing
$W = 2480; $H = 3508; $dpi = 300
$bmp = New-Object System.Drawing.Bitmap($W, $H)
$bmp.SetResolution($dpi, $dpi)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAlias
$g.Clear([System.Drawing.Color]::White)

$black = [System.Drawing.Brushes]::Black
$thin  = New-Object System.Drawing.Pen([System.Drawing.Color]::Black, 2)
$mid   = New-Object System.Drawing.Pen([System.Drawing.Color]::Black, 5)
$fat   = New-Object System.Drawing.Pen([System.Drawing.Color]::Black, 9)
$dash  = New-Object System.Drawing.Pen([System.Drawing.Color]::DimGray, 3)
$dash.DashStyle = 'Dash'

$fH  = New-Object System.Drawing.Font('Microsoft YaHei', 64, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fB  = New-Object System.Drawing.Font('Microsoft YaHei', 36, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
$fN  = New-Object System.Drawing.Font('Microsoft YaHei', 46, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

function Txt([string]$s, $font, [int]$x, [int]$y) { $g.DrawString($s, $font, $black, $x, $y) }

Txt 'DWGC 行程百分弧规（M10 定位用）' $fH 100 70
Txt '打印：A4，缩放必须选「实际大小 100%」' $fB 100 180
Txt '摆法：这张纸立在杆的摆动平面里，圆心十字对准转轴；' $fB 100 240
Txt '转动纸面，让 0% 射线贴住完全松手时的杆身、100% 射线贴住压到底的杆身。' $fB 100 296
Txt '两条射线同时贴合才算摆正；贴不住就把纸挪远/挪近（半径不影响，只看射线方向）。' $fB 100 352

# 弧规：圆心 (1240,2860)，半径 880，纸面 0-90 度代表 0-100% 行程
$cx = 1240; $cy = 2860; $r = 880
$g.DrawArc($fat, $cx - $r, $cy - $r, 2 * $r, 2 * $r, 180, 90)
# 基准线
$g.DrawLine($mid, [float]($cx - $r - 70), $cy, [float]($cx + $r + 20), $cy)

# 100 等分的细刻度 + 每 5% 中刻度 + 5 个主射线
for ($p = 0; $p -le 100; $p++) {
    $a = $p * 90.0 / 100.0
    $rad = ($a) * [Math]::PI / 180.0
    $dx = [Math]::Cos($rad); $dy = [Math]::Sin($rad)
    if ($p % 25 -eq 0) {
        $inner = $r - 300
    } elseif ($p % 5 -eq 0) {
        $inner = $r - 110
    } else {
        $inner = $r - 45
    }
    $p1 = New-Object System.Drawing.PointF([float]($cx + $inner * $dx), [float]($cy - $inner * $dy))
    $p2 = New-Object System.Drawing.PointF([float]($cx + $r * $dx), [float]($cy - $r * $dy))
    if ($p % 25 -eq 0) { $g.DrawLine($dash, $p1, $p2) }
    elseif ($p % 5 -eq 0) { $g.DrawLine($mid, $p1, $p2) }
    else { $g.DrawLine($thin, $p1, $p2) }
}

# 5 个主射线的标签
$labels = @(0, 25, 50, 75, 100)
foreach ($p in $labels) {
    $a = $p * 0.9
    $rad = $a * [Math]::PI / 180.0
    $dx = [Math]::Cos($rad); $dy = [Math]::Sin($rad)
    $s = "$p%"
    $sz = $g.MeasureString($s, $fN)
    $tx = $cx + ($r + 60) * $dx - $sz.Width / 2
    $ty = $cy - ($r + 60) * $dy - $sz.Height / 2
    $g.DrawString($s, $fN, $black, [float]$tx, [float]$ty)
}

# 圆心十字 + 说明
$g.DrawLine($fat, $cx - 46, $cy, $cx + 46, $cy)
$g.DrawLine($fat, $cx, $cy - 46, $cx, $cy + 46)
Txt '圆心：对准扳机转轴' $fB ($cx - 170) ($cy + 60)

Write-Output ("saved: " + $Out)
$g.Dispose()
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
