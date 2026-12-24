Add-Type -AssemblyName System.Drawing
$bmp = New-Object System.Drawing.Bitmap(1958,1222)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.Clear([System.Drawing.Color]::White)

function New-F([int]$px) {
    return New-Object System.Drawing.Font('SimSun', $px, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
}
$fLayer = New-F 38
$fLayerSub = New-F 30
$fTitle = New-F 46
$fSub = New-F 32
$fNote = New-F 30

$sf = New-Object System.Drawing.StringFormat
$sf.Alignment = [System.Drawing.StringAlignment]::Center
$sf.LineAlignment = [System.Drawing.StringAlignment]::Center

function Draw-Box($x,$y,$w,$h,$lw=3) {
    $pen = New-Object System.Drawing.Pen([System.Drawing.Color]::Black,$lw)
    $g.DrawRectangle($pen,$x,$y,$w,$h)
    $pen.Dispose()
}
function Draw-TextAt($text,$font,$x,$y,$w,$h) {
    $rect = New-Object System.Drawing.RectangleF($x,$y,$w,$h)
    $brush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::Black)
    $g.DrawString($text,$font,$brush,$rect,$sf)
    $brush.Dispose()
}
function Draw-Box2($x,$y,$w,$h,$title,$sub,$lw=3) {
    Draw-Box $x $y $w $h $lw
    Draw-TextAt $title $fTitle $x ($y+16) $w ($h*0.48)
    Draw-TextAt $sub $fSub $x ($y+$h*0.47) $w ($h*0.42)
}
function Draw-Line($x1,$y1,$x2,$y2,$lw=3) {
    $pen = New-Object System.Drawing.Pen([System.Drawing.Color]::Black,$lw)
    $g.DrawLine($pen,$x1,$y1,$x2,$y2)
    $pen.Dispose()
}
function Draw-Dash($x1,$y1,$x2,$y2,$lw=3) {
    $pen = New-Object System.Drawing.Pen([System.Drawing.Color]::Black,$lw)
    $pen.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
    $g.DrawLine($pen,$x1,$y1,$x2,$y2)
    $pen.Dispose()
}
function Draw-Arrow($x1,$y1,$x2,$y2,$both=$true,$dash=$false,$lw=4) {
    if ($dash) { Draw-Dash $x1 $y1 $x2 $y2 $lw } else { Draw-Line $x1 $y1 $x2 $y2 $lw }
    $dx=$x2-$x1; $dy=$y2-$y1; $len=[Math]::Sqrt($dx*$dx+$dy*$dy)
    $ux=$dx/$len; $uy=$dy/$len; $px=-$uy; $py=$ux; $a=14
    $brush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::Black)
    $p1 = New-Object System.Drawing.PointF([single]($x2),[single]($y2))
    $p2 = New-Object System.Drawing.PointF([single]($x2-$ux*$a+$px*6),[single]($y2-$uy*$a+$py*6))
    $p3 = New-Object System.Drawing.PointF([single]($x2-$ux*$a-$px*6),[single]($y2-$uy*$a-$py*6))
    $g.FillPolygon($brush,@($p1,$p2,$p3))
    if ($both) {
        $q1 = New-Object System.Drawing.PointF([single]($x1),[single]($y1))
        $q2 = New-Object System.Drawing.PointF([single]($x1+$ux*$a+$px*6),[single]($y1+$uy*$a+$py*6))
        $q3 = New-Object System.Drawing.PointF([single]($x1+$ux*$a-$px*6),[single]($y1+$uy*$a-$py*6))
        $g.FillPolygon($brush,@($q1,$q2,$q3))
    }
    $brush.Dispose()
}

# 左侧层名只用文字，不再画悬空方框
Draw-TextAt '云平台配置层' $fLayer 20 90 300 110
Draw-TextAt '应用层' $fLayer 20 340 300 70
Draw-TextAt '上位机与移动端' $fLayerSub 20 425 300 60
Draw-TextAt '无线链路层' $fLayer 20 640 300 90
Draw-TextAt '终端层' $fLayer 20 950 300 100

# 模块框
Draw-Box2 480 60 1000 140 'OneNET 云平台' '配置档案 · 升级包信息'
Draw-Box2 360 320 660 175 '上位机' '显示 · 配置 · 诊断'
Draw-Box2 1100 320 780 175 '移动端' '配置 · 校准引导 · 备份'
Draw-Box2 360 610 1480 160 'Wi-Fi / UDP 局域网' '采集上报 · 参数下发'
Draw-Box2 330 900 600 190 '终端采集与处理' '摇杆 · 扳机 · 按键 · 体感'
Draw-Box2 1100 900 790 190 '输出与存储' 'USB HID · OLED · NVS'

# 所有模块均接入数据流：云端由终端侧 MQTT 同步（沿左侧空白走廊绕行，不穿过模块框）
Draw-Arrow 300 130 480 130 $false $true 4
Draw-Dash 300 130 300 995 4
Draw-Arrow 300 995 330 995 $false $false 4
Draw-TextAt 'MQTT 档案 / OTA' $fNote 325 212 380 50

Draw-Arrow 690 610 690 495 $true $false 4
Draw-TextAt '上报 / 下发' $fNote 725 525 280 50

Draw-Arrow 1490 610 1490 495 $true $false 4
Draw-TextAt '配置 / 备份' $fNote 1525 525 280 50

Draw-Arrow 690 900 690 770 $true $false 4
Draw-TextAt '采集数据 / 参数下发' $fNote 725 805 380 50

Draw-Arrow 930 995 1100 995 $false $false 4
Draw-TextAt '本地输出' $fNote 930 930 175 55

$out = 'D:\DWGC\_t\figcheck\figs_simple\image2_connected.png'
$bmp.Save($out,[System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output ('SAVED ' + $out)