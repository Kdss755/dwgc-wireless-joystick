# 生成可打印量角器（A4 / 300 dpi / 实际大小 1:1）
# 用法: powershell -ExecutionPolicy Bypass -File m10_make_protractor.ps1
param([string]$Out = 'D:\DWGC\_t\ang_scale.png')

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
$mid   = New-Object System.Drawing.Pen([System.Drawing.Color]::Black, 4)
$fat   = New-Object System.Drawing.Pen([System.Drawing.Color]::Black, 8)
$gray  = New-Object System.Drawing.Pen([System.Drawing.Color]::Gray, 2)

$fTitle = New-Object System.Drawing.Font('Microsoft YaHei', 72, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$fBody  = New-Object System.Drawing.Font('Microsoft YaHei', 40, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
$fTick  = New-Object System.Drawing.Font('Consolas', 36, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
$fNum   = New-Object System.Drawing.Font('Consolas', 52, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)

function Txt([string]$s, $font, [int]$x, [int]$y) { $g.DrawString($s, $font, $black, $x, $y) }

# ---- 顶部说明（逐行留足间距）----
Txt 'DWGC 扳机角度量规（M10）' $fTitle 110 80
Txt '打印设置：A4，纸张缩放必须选「实际大小 100%」，不要选「适应页面」' $fBody 110 190
Txt '打完先用尺子量下面这条 100 mm 校准条：正好 100 mm 才可用，否则重打' $fBody 110 250

# ---- 100 mm 校准条（100 mm x 300 dpi = 1181 px）----
$barX = 110; $barY = 400; $barLen = 1181
$g.DrawLine($fat, $barX, $barY, $barX + $barLen, $barY)
for ($i = 0; $i -le 100; $i += 5) {
    $x = $barX + [int]($barLen * $i / 100.0)
    $len = if ($i % 10 -eq 0) { 42 } else { 24 }
    $g.DrawLine($thin, $x, $barY - $len, $x, $barY)
}
Txt '0' $fTick ($barX - 8) ($barY + 14)
Txt '100 mm' $fTick ($barX + $barLen - 120) ($barY + 14)

# ---- 量角器：圆心 (1240,2350)，半径 780，0-90 度 ----
$cx = 1240; $cy = 2350; $r = 780
$g.DrawLine($mid, $cx - $r - 90, $cy, $cx + $r + 90, $cy)
$g.DrawArc($fat,  $cx - $r, $cy - $r, 2 * $r, 2 * $r, 180, 90)
$g.DrawArc($gray, ($cx - $r + 60), ($cy - $r + 60), 2 * ($r - 60), 2 * ($r - 60), 180, 90)
$g.DrawArc($gray, ($cx - $r + 240), ($cy - $r + 240), 2 * ($r - 240), 2 * ($r - 240), 180, 90)

for ($a = 0; $a -le 90; $a++) {
    $rad = $a * [Math]::PI / 180.0
    $dx = [Math]::Cos($rad); $dy = [Math]::Sin($rad)
    $inner = if ($a % 5 -eq 0) { $r - 80 } else { $r - 40 }
    $p1 = New-Object System.Drawing.PointF([float]($cx + $inner * $dx), [float]($cy - $inner * $dy))
    $p2 = New-Object System.Drawing.PointF([float]($cx + $r * $dx), [float]($cy - $r * $dy))
    if ($a % 5 -eq 0) { $g.DrawLine($mid, $p1, $p2) } else { $g.DrawLine($thin, $p1, $p2) }
    if ($a % 10 -eq 0) {
        $s = "$a"
        $sz = $g.MeasureString($s, $fNum)
        $tx = $cx + ($r + 70) * $dx - $sz.Width / 2
        $ty = $cy - ($r + 70) * $dy - $sz.Height / 2
        $g.DrawString($s, $fNum, $black, [float]$tx, [float]$ty)
    }
}

# 圆心十字
$g.DrawLine($fat, $cx - 40, $cy, $cx + 40, $cy)
$g.DrawLine($fat, $cx, $cy - 40, $cx, $cy + 40)
Txt '圆心：对准扳机转轴' $fBody ($cx - 150) ($cy + 55)

# ---- 底部用法 ----
$y = 2700
Txt '用法' $fBody 110 $y; $y += 58
$steps = @(
 '1) 裁下本页，圆心十字对准扳机转轴；0 度基准线对齐扳机完全松开时的杆身方向',
 '2) 先走一遍机械限位，读出松手角 theta0 与压到底角 theta1（这就是全行程）',
 '3) 跑 m10_trigger.ps1：在 0 / 25 / 50 / 75 / 100 % 五个角度位置各按住 2 s',
 '4) 判据：两端到 +/-1000，中点约 0，五点对直线的最大偏差 <= 3% FS'
)
foreach ($t in $steps) { Txt $t $fBody 130 $y; $y += 56 }

$g.Dispose()
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
Write-Output ("saved: " + $Out + "  (" + $W + "x" + $H + " @300dpi, A4)")
