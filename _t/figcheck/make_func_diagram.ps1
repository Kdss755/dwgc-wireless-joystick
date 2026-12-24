Add-Type -AssemblyName System.Drawing
$S = 12.0
$W = 140.0; $H = 74.5
$pxW = [int]($W * $S); $pxH = [int]($H * $S)
$bmp = New-Object System.Drawing.Bitmap($pxW, $pxH)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.Clear([System.Drawing.Color]::White)
$black = [System.Drawing.Color]::Black

function New-Font([int]$px) {
    return New-Object System.Drawing.Font('SimSun', $px, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
}
$fRoot = New-Font 51
$fHead = New-Font 44
$fBox  = New-Font 36

$sf = New-Object System.Drawing.StringFormat
$sf.Alignment = [System.Drawing.StringAlignment]::Center
$sf.LineAlignment = [System.Drawing.StringAlignment]::Center

function Draw-Box([double]$x0,[double]$y0,[double]$x1,[double]$y1,[string]$text,$font,[double]$lw=1.2) {
    $px0 = [single]($x0*$S); $py0 = [single](($H-$y1)*$S)
    $pw = [single](($x1-$x0)*$S); $ph = [single](($y1-$y0)*$S)
    $penW = [single]([Math]::Max(1, [Math]::Round($lw * $S * 25.4 / 72.0)))
    $pen = New-Object System.Drawing.Pen($black, $penW)
    $g.DrawRectangle($pen, $px0, $py0, $pw, $ph)
    $pen.Dispose()
    $rect = New-Object System.Drawing.RectangleF($px0, $py0, $pw, $ph)
    $brush = New-Object System.Drawing.SolidBrush($black)
    $g.DrawString($text, $font, $brush, $rect, $sf)
    $brush.Dispose()
}
function Draw-Line([double]$x1,[double]$y1,[double]$x2,[double]$y2,[double]$lw=1.2) {
    $penW = [single]([Math]::Max(1, [Math]::Round($lw * $S * 25.4 / 72.0)))
    $pen = New-Object System.Drawing.Pen($black, $penW)
    $g.DrawLine($pen, [single]($x1*$S), [single](($H-$y1)*$S), [single]($x2*$S), [single](($H-$y2)*$S))
    $pen.Dispose()
}

# Root
Draw-Box 32 64.5 108 72.5 '无线体感游戏摇杆系统' $fRoot 1.4
Draw-Line 70 64.5 70 59.5
Draw-Line 46.5 59.5 116 59.5
Draw-Line 46.5 59.5 46.5 57.0
Draw-Line 116 59.5 116 57.0

# Headers
Draw-Box 3 50.5 90 57.0 '终端固件（ESP32-S3）' $fHead 1.4
Draw-Box 94 50.5 138 57.0 '上位机与移动端' $fHead 1.4

# Left 8 function blocks
$left = @(
    @('摇杆与扳机采集','滤波与死区处理'),
    @('坐标映射与双模输出','无线传输与链路保持'),
    @('校准模式','电源与异常管理'),
    @('参数存储','体感姿态输入')
)
$rowH = 8.2; $rowGap = 2.2; $topY = 48.0
$centersLeft = @()
for ($r=0; $r -lt 4; $r++) {
    $y1 = $topY - $r*($rowH+$rowGap)
    $y0 = $y1 - $rowH
    $cy = ($y0+$y1)/2.0
    $centersLeft += $cy
    Draw-Box 5 $y0 45 $y1 $left[$r][0] $fBox
    Draw-Box 49 $y0 89 $y1 $left[$r][1] $fBox
}
Draw-Line 47 50.5 47 $centersLeft[3]
foreach ($cy in $centersLeft) { Draw-Line 45 $cy 49 $cy }

# Right 5 function blocks
$right = @('实时显示','按键映射与宏定义','移动端配置与引导','配置档案管理','辅助诊断')
$rh = 7.2; $rg = 1.8; $rtop = 48.4
$centersRight = @()
for ($r=0; $r -lt 5; $r++) {
    $y1 = $rtop - $r*($rh+$rg)
    $y0 = $y1 - $rh
    $cy = ($y0+$y1)/2.0
    $centersRight += $cy
    Draw-Box 98 $y0 136 $y1 $right[$r] $fBox
}
Draw-Line 96 50.5 96 $centersRight[4]
foreach ($cy in $centersRight) { Draw-Line 96 $cy 98 $cy }

$out = 'D:\DWGC\_t\figcheck\func_modules_new.png'
$bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output ("SAVED=" + (Test-Path -LiteralPath $out) + " SIZE=" + (Get-Item -LiteralPath $out).Length)