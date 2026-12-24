Add-Type -AssemblyName System.Drawing

function New-Bmp([int]$w,[int]$h) {
    $bmp = New-Object System.Drawing.Bitmap($w,$h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.Clear([System.Drawing.Color]::White)
    return @($bmp,$g)
}
function New-F([int]$px,[bool]$bold=$false) {
    $style = [System.Drawing.FontStyle]::Regular
    if ($bold) { $style = [System.Drawing.FontStyle]::Bold }
    return New-Object System.Drawing.Font('SimSun', $px, $style, [System.Drawing.GraphicsUnit]::Pixel)
}
function New-CenterSF {
    $sf = New-Object System.Drawing.StringFormat
    $sf.Alignment = [System.Drawing.StringAlignment]::Center
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    return $sf
}
function Draw-Box($g,[single]$x,[single]$y,[single]$w,[single]$h,[string]$text,$font,[single]$lw=3) {
    $pen = New-Object System.Drawing.Pen([System.Drawing.Color]::Black,$lw)
    $g.DrawRectangle($pen,$x,$y,$w,$h)
    $pen.Dispose()
    $rect = New-Object System.Drawing.RectangleF($x,$y,$w,$h)
    $brush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::Black)
    $g.DrawString($text,$font,$brush,$rect,(New-CenterSF))
    $brush.Dispose()
}
function Draw-Text($g,[string]$text,$font,[single]$x,[single]$y,[single]$w,[single]$h) {
    $rect = New-Object System.Drawing.RectangleF($x,$y,$w,$h)
    $brush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::Black)
    $g.DrawString($text,$font,$brush,$rect,(New-CenterSF))
    $brush.Dispose()
}
function Draw-Line($g,[single]$x1,[single]$y1,[single]$x2,[single]$y2,[single]$lw=3) {
    $pen = New-Object System.Drawing.Pen([System.Drawing.Color]::Black,$lw)
    $g.DrawLine($pen,$x1,$y1,$x2,$y2)
    $pen.Dispose()
}
function Draw-Dash($g,[single]$x1,[single]$y1,[single]$x2,[single]$y2,[single]$lw=3) {
    $pen = New-Object System.Drawing.Pen([System.Drawing.Color]::Black,$lw)
    $pen.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
    $g.DrawLine($pen,$x1,$y1,$x2,$y2)
    $pen.Dispose()
}
function Draw-Arrow($g,[single]$x1,[single]$y1,[single]$x2,[single]$y2,[bool]$both=$true,[bool]$dash=$false,[single]$lw=3) {
    if ($dash) { Draw-Dash $g $x1 $y1 $x2 $y2 $lw } else { Draw-Line $g $x1 $y1 $x2 $y2 $lw }
    $dx = $x2-$x1; $dy = $y2-$y1
    $len = [Math]::Sqrt($dx*$dx+$dy*$dy)
    $ux = $dx/$len; $uy = $dy/$len
    $px = -$uy; $py = $ux
    $a = 13
    $p1 = New-Object System.Drawing.PointF([single]($x2), [single]($y2))
    $p2 = New-Object System.Drawing.PointF([single]($x2-$ux*$a+$px*6), [single]($y2-$uy*$a+$py*6))
    $p3 = New-Object System.Drawing.PointF([single]($x2-$ux*$a-$px*6), [single]($y2-$uy*$a-$py*6))
    $brush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::Black)
    $g.FillPolygon($brush,@($p1,$p2,$p3))
    if ($both) {
        $q1 = New-Object System.Drawing.PointF([single]($x1), [single]($y1))
        $q2 = New-Object System.Drawing.PointF([single]($x1+$ux*$a+$px*6), [single]($y1+$uy*$a+$py*6))
        $q3 = New-Object System.Drawing.PointF([single]($x1+$ux*$a-$px*6), [single]($y1+$uy*$a-$py*6))
        $g.FillPolygon($brush,@($q1,$q2,$q3))
    }
    $brush.Dispose()
}

# ============ image1: 功能模块图 ============
$bmp,$g = New-Bmp 1680 894
$fRoot = New-F 54
$fHead = New-F 44
$fBox  = New-F 38
Draw-Box $g 440 40 800 112 '无线体感游戏摇杆系统' $fRoot 4
Draw-Line $g 840 152 840 222 4
Draw-Box $g 440 222 800 94 '终端固件' $fHead 4
Draw-Line $g 840 316 840 792 3
$left = @('摇杆与扳机采集','滤波与死区处理','坐标映射与双模输出','无线传输与链路保持','校准模式','电源与异常管理','参数存储','体感姿态输入')
for ($r=0; $r -lt 4; $r++) {
    $y = 350 + $r*126
    $cy = $y + 46
    Draw-Box $g 220 $y 520 92 $left[2*$r] $fBox 3
    Draw-Box $g 940 $y 520 92 $left[2*$r+1] $fBox 3
    Draw-Line $g 740 $cy 840 $cy 3
    Draw-Line $g 840 $cy 940 $cy 3
}
$bmp.Save('D:\DWGC\_t\figcheck\figs_simple\image1.png',[System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ============ image2: 系统总体结构 ============
$bmp,$g = New-Bmp 1958 1222
$fLayer = New-F 38
$fMain  = New-F 46
$fSub   = New-F 34
$fNote  = New-F 30
$rows = @(
    @{y=50;  h=190; label="云平台配置层"},
    @{y=290; h=260; label="应用层`n上位机与移动端"},
    @{y=610; h=220; label="无线链路层"},
    @{y=880; h=260; label="终端层"}
)
foreach ($row in $rows) {
    Draw-Box $g 30 $row.y 245 $row.h $row.label $fLayer 3
}
# cloud
Draw-Box $g 520 78 980 136 "OneNET 云平台`n配置档案 · 升级包信息" $fMain 3
# app
Draw-Box $g 360 330 720 190 "上位机`n显示 · 配置 · 诊断" $fMain 3
Draw-Box $g 1140 330 760 190 "移动端`n配置 · 校准引导 · 备份" $fMain 3
# wireless
Draw-Box $g 470 640 1220 165 "Wi-Fi / UDP 局域网`n采集上报 · 参数下发" $fMain 3
# terminal
Draw-Box $g 360 910 660 200 "终端采集与处理`n摇杆 · 扳机 · 按键 · 体感" $fMain 3
Draw-Box $g 1100 910 800 200 "输出与存储`nUSB HID · OLED · NVS" $fMain 3
# arrows: terminal <-> wireless, wireless <-> app, app <-> cloud
Draw-Arrow $g 690 910 690 805 $true $false 4
Draw-Text $g '采集数据' $fNote 710 835 220 50
Draw-Arrow $g 690 640 690 520 $true $false 4
Draw-Text $g '上报 / 下发' $fNote 710 555 260 50
Draw-Arrow $g 690 330 690 214 $true $true 4
Draw-Text $g '档案 / OTA' $fNote 710 250 260 50
$bmp.Save('D:\DWGC\_t\figcheck\figs_simple\image2.png',[System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()

# ============ image3: 终端数据处理流程 ============
$bmp,$g = New-Bmp 1792 1434
$fMain = New-F 44
$fSub  = New-F 34
$main = @(
    @('① 定时采样','四轴 / 扳机 / 按键 / 体感'),
    @('② 滤波与死区处理','平滑滤波 · 回中死区 · 按键消抖'),
    @('③ 校准与坐标映射','零点/端点校准 · 分段映射 · 归一化'),
    @('④ 数据封装','摇杆坐标 · 按键 · 供电 · 体感'),
    @('⑤ 输出与链路','USB HID · UDP 上报 · 断线回中')
)
$ys = @(90,350,610,870,1130)
for ($i=0; $i -lt 5; $i++) {
    $y = $ys[$i]
    $text = $main[$i][0] + "`n" + $main[$i][1]
    Draw-Box $g 110 $y 900 180 $text $fMain 4
    if ($i -lt 4) {
        Draw-Arrow $g 560 ($y+180) 560 ($ys[$i+1]) $false $false 4
    }
}
# side branch: body
Draw-Box $g 1110 90 600 180 "体感支路`n姿态解算 · 独立上报" $fMain 4
Draw-Arrow $g 1010 180 1110 180 $false $false 4
# calibration block
Draw-Box $g 1110 610 600 180 "校准与参数`n一键校准 · 参数保存/加载" $fMain 4
Draw-Arrow $g 1110 700 1010 700 $false $true 4
$bmp.Save('D:\DWGC\_t\figcheck\figs_simple\image3.png',[System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output 'SAVED 3 SIMPLE FIGURES'