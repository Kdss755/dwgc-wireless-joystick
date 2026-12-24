Add-Type -AssemblyName System.Drawing
$bmp = New-Object System.Drawing.Bitmap(1958,1222)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.Clear([System.Drawing.Color]::White)

function New-F([int]$px) {
    return New-Object System.Drawing.Font('SimSun', $px, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
}
$fLayer = New-F 36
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
    Draw-TextAt $title $fTitle $x ($y+18) $w ($h*0.48)
    Draw-TextAt $sub $fSub $x ($y+$h*0.47) $w ($h*0.42)
}
function Draw-Layer($y,$h,$title,$sub='') {
    Draw-Box 20 $y 320 $h 3
    if ($sub -eq '') {
        Draw-TextAt $title $fLayer 20 ($y+10) 320 ($h-20)
    } else {
        Draw-TextAt $title $fLayer 20 ($y+$h*0.16) 320 ($h*0.42)
        Draw-TextAt $sub $fLayerSub 20 ($y+$h*0.48) 320 ($h*0.38)
    }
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
    $ux=$dx/$len; $uy=$dy/$len; $px=-$uy; $py=$ux; $a=13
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

Draw-Layer 50 190 '云平台配置层'
Draw-Layer 290 260 '应用层' '上位机与移动端'
Draw-Layer 610 220 '无线链路层'
Draw-Layer 880 260 '终端层'

Draw-Box2 520 75 980 145 'OneNET 云平台' '配置档案 · 升级包信息'
Draw-Box2 380 330 720 190 '上位机' '显示 · 配置 · 诊断'
Draw-Box2 1160 330 740 190 '移动端' '配置 · 校准引导 · 备份'
Draw-Box2 470 640 1220 165 'Wi-Fi / UDP 局域网' '采集上报 · 参数下发'
Draw-Box2 380 910 680 200 '终端采集与处理' '摇杆 · 扳机 · 按键 · 体感'
Draw-Box2 1120 910 780 200 '输出与存储' 'USB HID · OLED · NVS'

Draw-Arrow 710 910 710 805 $false $false 4
Draw-TextAt '采集数据' $fNote 735 835 220 50
Draw-Arrow 710 640 710 520 $true $false 4
Draw-TextAt '上报 / 下发' $fNote 735 555 260 50
Draw-Arrow 710 330 710 220 $true $true 4
Draw-TextAt '档案 / OTA' $fNote 735 252 260 50

$out = 'D:\DWGC\_t\figcheck\figs_simple\image2.png'
$bmp.Save($out,[System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output ('SAVED ' + $out)