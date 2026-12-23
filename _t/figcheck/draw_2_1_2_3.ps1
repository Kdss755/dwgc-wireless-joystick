$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$script:pxcm = 128.0
$script:dpi = $script:pxcm * 2.54
$script:outDir = 'D:\DWGC\_t\figcheck'

function New-Fig([double]$wcm, [double]$hcm) {
    $w = [int][math]::Round($wcm * $script:pxcm)
    $h = [int][math]::Round($hcm * $script:pxcm)
    $bmp = New-Object System.Drawing.Bitmap $w, $h
    $bmp.SetResolution([float]$script:dpi, [float]$script:dpi)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.Clear([System.Drawing.Color]::White)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAlias
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    return @{ bmp = $bmp; g = $g }
}

function New-Pen([double]$widthPt, [bool]$dash = $false) {
    $p = New-Object System.Drawing.Pen ([System.Drawing.Color]::Black), ([float]($widthPt * $script:dpi / 72.0))
    $p.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Miter
    if ($dash) { $p.DashPattern = @(4, 2.5) }
    return $p
}

function New-Font([double]$sizePt, [bool]$bold = $false) {
    $style = [System.Drawing.FontStyle]::Regular
    if ($bold) { $style = [System.Drawing.FontStyle]::Bold }
    return New-Object System.Drawing.Font '宋体', ([float]$sizePt), $style, ([System.Drawing.GraphicsUnit]::Point)
}

function Draw-Box($g, [double]$x, [double]$y, [double]$w, [double]$h, [bool]$dash = $false, [double]$widthPt = 1.25) {
    $pen = New-Pen $widthPt $dash
    $px = [float]($x * $script:pxcm); $py = [float]($y * $script:pxcm)
    $pw = [float]($w * $script:pxcm); $ph = [float]($h * $script:pxcm)
    $g.FillRectangle([System.Drawing.Brushes]::White, $px, $py, $pw, $ph)
    $g.DrawRectangle($pen, $px, $py, $pw, $ph)
    $pen.Dispose()
}

function Draw-Text($g, [string]$text, $font, $brush, [double]$x, [double]$y, [double]$w, [double]$h, [string]$align = 'center') {
    $sf = New-Object System.Drawing.StringFormat
    $sf.FormatFlags = [System.Drawing.StringFormatFlags]::NoWrap -bor [System.Drawing.StringFormatFlags]::NoClip
    if ($align -eq 'center') {
        $sf.Alignment = [System.Drawing.StringAlignment]::Center
        $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    } elseif ($align -eq 'left') {
        $sf.Alignment = [System.Drawing.StringAlignment]::Near
        $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    } else {
        $sf.Alignment = [System.Drawing.StringAlignment]::Far
        $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    }
    $rect = New-Object System.Drawing.RectangleF ([float]($x * $script:pxcm)), ([float]($y * $script:pxcm)), ([float]($w * $script:pxcm)), ([float]($h * $script:pxcm))
    $g.DrawString($text, $font, $brush, $rect, $sf)
    $sf.Dispose()
}

function Draw-Stack($g, [double]$x, [double]$y, [double]$w, [double]$h, $lines, [double]$lineGap = 0.06) {
    $metas = @()
    $total = 0.0
    foreach ($l in $lines) {
        $f = New-Font $l.s ([bool]$l.b)
        $m = $g.MeasureString($l.t, $f)
        $lh = ($f.GetHeight($g) / $script:pxcm)
        $metas += @{ t = $l.t; f = $f; w = ($m.Width / $script:pxcm); h = $lh }
        $total += $lh
    }
    $total += $lineGap * ($lines.Count - 1)
    if ($total -gt $h) { Write-Host ("WARN v-overflow: total {0:N2} > box h {1:N2} :: {2}" -f $total, $h, $metas[0].t) -ForegroundColor Magenta }
    $cur = $y + ($h - $total) / 2.0
    foreach ($m in $metas) {
        if ($m.w -gt ($w - 0.03)) { Write-Host ("WARN h-overflow: {0} width {1:N2} > box {2:N2}" -f $m.t, $m.w, $w) -ForegroundColor Yellow }
        Draw-Text $g $m.t $m.f ([System.Drawing.Brushes]::Black) $x $cur $w $m.h 'center'
        $cur += $m.h + $lineGap
        $m.f.Dispose()
    }
}

function Draw-Head($g, [double]$tipX, [double]$tipY, [double]$angle, [double]$sizeCm = 0.24) {
    $dirX = [math]::Cos($angle); $dirY = [math]::Sin($angle)
    $bx = $tipX - $sizeCm * $dirX; $by = $tipY - $sizeCm * $dirY
    $pxv = -$dirY; $pyv = $dirX
    $hw = $sizeCm * 0.36
    $pts = @(
        (New-Object System.Drawing.PointF ([float]($tipX * $script:pxcm)), ([float]($tipY * $script:pxcm))),
        (New-Object System.Drawing.PointF ([float](($bx + $pxv * $hw) * $script:pxcm)), ([float](($by + $pyv * $hw) * $script:pxcm))),
        (New-Object System.Drawing.PointF ([float](($bx - $pxv * $hw) * $script:pxcm)), ([float](($by - $pyv * $hw) * $script:pxcm)))
    )
    $g.FillPolygon([System.Drawing.Brushes]::Black, $pts)
}

function Draw-Poly($g, $pts, [bool]$dash = $false, [bool]$headEnd = $true, [bool]$headStart = $false, [double]$widthPt = 1.25, [double]$headSize = 0.24) {
    $pen = New-Pen $widthPt $dash
    $gp = @()
    foreach ($p in $pts) { $gp += New-Object System.Drawing.PointF ([float]($p[0] * $script:pxcm)), ([float]($p[1] * $script:pxcm)) }
    if ($gp.Count -gt 2) { $g.DrawLines($pen, [System.Drawing.PointF[]]$gp) } else { $g.DrawLine($pen, $gp[0], $gp[1]) }
    if ($headEnd) {
        $a = $pts[$pts.Count - 2]; $b = $pts[$pts.Count - 1]
        $ang = [math]::Atan2(($b[1] - $a[1]), ($b[0] - $a[0]))
        Draw-Head $g $b[0] $b[1] $ang $headSize
    }
    if ($headStart) {
        $a = $pts[1]; $b = $pts[0]
        $ang = [math]::Atan2(($b[1] - $a[1]), ($b[0] - $a[0]))
        Draw-Head $g $b[0] $b[1] $ang $headSize
    }
    $pen.Dispose()
}

function Draw-Line($g, [double]$x1, [double]$y1, [double]$x2, [double]$y2, [bool]$dash = $false, [double]$widthPt = 1.25) {
    $pen = New-Pen $widthPt $dash
    $g.DrawLine($pen, [float]($x1 * $script:pxcm), [float]($y1 * $script:pxcm), [float]($x2 * $script:pxcm), [float]($y2 * $script:pxcm))
    $pen.Dispose()
}

function Draw-LineText($g, [string]$text, [double]$sizePt, [double]$x, [double]$y, [double]$w, [double]$h, [string]$align = 'center') {
    $f = New-Font $sizePt $false
    $m = $g.MeasureString($text, $f)
    $mw = $m.Width / $script:pxcm
    if ($mw -gt $w + 0.01) { Write-Host ("WARN label overflow: {0} width {1:N2} > {2:N2}" -f $text, $mw, $w) -ForegroundColor Yellow }
    Draw-Text $g $text $f ([System.Drawing.Brushes]::Black) $x $y $w $h $align
    $f.Dispose()
}

function Save-Fig($fig, [string]$name) {
    $path = Join-Path $script:outDir $name
    $fig.bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $fig.g.Dispose(); $fig.bmp.Dispose()
    Write-Host "saved $path"
}

# ============================================================
# FIGURE 2.1  Functional module diagram  (14.0 x 7.45 cm)
# ============================================================
function Make-Fig21 {
    $fig = New-Fig 14.0 7.45; $g = $fig.g

    Draw-Box $g 4.30 0.22 5.40 0.90
    Draw-Stack $g 4.30 0.22 5.40 0.90 @(@{ t = '无线体感游戏摇杆系统'; s = 14; b = $false })

    Draw-Box $g 0.25 1.72 10.00 0.70
    Draw-Stack $g 0.25 1.72 10.00 0.70 @(@{ t = '终端固件（ESP32-S3）'; s = 12; b = $false })
    Draw-Box $g 10.65 1.72 3.10 0.70
    Draw-Stack $g 10.65 1.72 3.10 0.70 @(@{ t = '上位机与移动端'; s = 11; b = $false })

    Draw-Line $g 7.00 1.12 7.00 1.42
    Draw-Line $g 5.25 1.42 12.20 1.42
    Draw-Line $g 5.25 1.42 5.25 1.72
    Draw-Line $g 12.20 1.42 12.20 1.72

    $modules = @(
        @{ name = '数据采集'; subs = @(
            @('四轴与扳机', '模拟量采集'),
            @('三路按键', '扫描与消抖'),
            @('六轴体感', '姿态读取')
        ) },
        @{ name = '信号处理'; subs = @(
            @('组合滤波', 'MA＋低通'),
            @('圆形死区', '半径可调'),
            @('分段映射', '两段折线'),
            @('体感解算', '互补滤波')
        ) },
        @{ name = '通信输出'; subs = @(
            @('UDP 上报', '100 帧/s'),
            @('心跳与 ack', '断线判定'),
            @('断线回中', '1 帧内完成'),
            @('USB HID', '免驱 1 ms')
        ) },
        @{ name = '校准与存储'; subs = @(
            @('一键校准', '零点＋端点'),
            @('漂移检测', '阈值 60 mV'),
            @('四套档案', '掉电不丢失'),
            @('按键映射', '与组合宏')
        ) },
        @{ name = '电源与交互'; subs = @(
            @('供电检测', '1∶1 分压'),
            @('欠压提示', '＜2.9 V'),
            @('待机 / 深睡', 'A/B 键唤醒'),
            @('OLED 显示', '状态与引导')
        ) }
    )

    $totalW = 10.0; $gap = 0.18; $colW = ($totalW - 4 * $gap) / 5.0; $x0 = 0.25
    for ($i = 0; $i -lt 5; $i++) {
        $cx = $x0 + $i * ($colW + $gap)
        Draw-Line $g ($cx + $colW / 2) 2.42 ($cx + $colW / 2) 2.72
        Draw-Box $g $cx 2.72 $colW 0.62
        Draw-Stack $g $cx 2.72 $colW 0.62 @(@{ t = $modules[$i].name; s = 9.2; b = $false })

        $subs = $modules[$i].subs
        $sx = $cx + 0.17; $sw = $colW - 0.17; $sh = 0.80; $sgap = 0.14; $top = 3.55
        $spineX = $cx + 0.075
        $lastCenter = $top + ($subs.Count - 1) * ($sh + $sgap) + $sh / 2
        Draw-Line $g $spineX 3.34 $spineX $lastCenter
        for ($j = 0; $j -lt $subs.Count; $j++) {
            $sy = $top + $j * ($sh + $sgap)
            $cy = $sy + $sh / 2
            Draw-Line $g $spineX $cy ($sx + 0.01) $cy
            Draw-Box $g $sx $sy $sw $sh
            $lines = @(
                @{ t = $subs[$j][0]; s = 7.6; b = $false },
                @{ t = $subs[$j][1]; s = 7.6; b = $false }
            )
            Draw-Stack $g $sx $sy $sw $sh $lines 0.05
        }
    }

    $subs2 = @('实时波形显示', '按键映射与宏', '参数配置与引导', '配置档案管理', '辅助诊断建议')
    $sx2 = 10.95; $sw2 = 2.80; $sh2 = 0.64; $sgap2 = 0.12; $top2 = 2.95
    $spineX2 = 10.80
    $lastCenter2 = $top2 + ($subs2.Count - 1) * ($sh2 + $sgap2) + $sh2 / 2
    Draw-Line $g $spineX2 2.42 $spineX2 $lastCenter2
    for ($j = 0; $j -lt $subs2.Count; $j++) {
        $sy = $top2 + $j * ($sh2 + $sgap2)
        $cy = $sy + $sh2 / 2
        Draw-Line $g $spineX2 $cy ($sx2 + 0.01) $cy
        Draw-Box $g $sx2 $sy $sw2 $sh2
        Draw-Stack $g $sx2 $sy $sw2 $sh2 @(@{ t = $subs2[$j]; s = 8.6; b = $false })
    }

    Save-Fig $fig 'new_fig1.png'
}

# ============================================================
# FIGURE 2.3  Terminal data processing flowchart (14.0 x 11.2 cm)
# ============================================================
function Make-Fig23 {
    $fig = New-Fig 14.0 11.2; $g = $fig.g
    $mx = 1.30; $mw = 7.60; $mc = $mx + $mw / 2.0

    # start pill
    $pen = New-Pen 1.25
    $rx = 3.35; $ry = 0.14; $rw = 3.60; $rh = 0.52; $rad = 0.26
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $px = [float]($rx * $script:pxcm); $py = [float]($ry * $script:pxcm); $pw = [float]($rw * $script:pxcm); $ph = [float]($rh * $script:pxcm); $pd = [float]($rad * 2 * $script:pxcm)
    $path.AddArc($px, $py, $pd, $pd, 180, 90); $path.AddArc($px + $pw - $pd, $py, $pd, $pd, 270, 90)
    $path.AddArc($px + $pw - $pd, $py + $ph - $pd, $pd, $pd, 0, 90); $path.AddArc($px, $py + $ph - $pd, $pd, $pd, 90, 90)
    $path.CloseFigure()
    $g.FillPath([System.Drawing.Brushes]::White, $path); $g.DrawPath($pen, $path); $path.Dispose(); $pen.Dispose()
    Draw-Stack $g $rx $ry $rw $rh @(@{ t = '开始（5 ms 采样周期）'; s = 8.6; b = $false })

    $boxes = @(
        @{ y = 0.84; h = 1.32; title = '① 定时采样（200 Hz，5 ms）'; body = @(
            '六路 ADC：四轴、扳机、供电分压（1∶1）',
            '三路按键（20 ms 消抖）＋ MPU6050 六轴 100 Hz') },
        @{ y = 2.38; h = 1.20; title = '② 组合滤波：3 点滑动平均＋一阶低通'; body = @(
            'τ=3.3 ms，α≈0.78，群延迟≈6.4 ms',
            '（实测 6.39 / 6.34 ms）') },
        @{ y = 3.80; h = 1.16; title = '③ 圆形死区（mV 空间按半径判定）'; body = @(
            '半径 2%–10% 可调，默认 5%',
            '死区内输出 0，消除回中抖动与斜向跳变') },
        @{ y = 5.18; h = 1.20; title = '④ 分段线性映射（两段折线）'; body = @(
            '零点＋端点两点标定，正/负半程分别归一化',
            '内圈斜率≈0.50，外圈≈1.21') },
        @{ y = 6.60; h = 1.14; title = '⑤ 归一化输出'; body = @(
            '摇杆四轴 ±2000，扳机 ±1000',
            'USB HID 再降位为 8 位 −127～+127') },
        @{ y = 7.96; h = 1.16; title = '⑥ 帧封装（16 B 定长，序号递增）'; body = @(
            '主帧 0xA5：轴值＋按键位域＋供电电压',
            '100 帧/s；心跳帧 0xA6 为 10 帧/s') },
        @{ y = 9.34; h = 1.72; title = '⑦ 输出与链路'; body = @(
            'UDP 100 帧/s＋心跳 10 帧/s；USB HID 1 ms 轮询',
            '上位机回 2 B ack（0xA7），200 ms 未收即判离线',
            '1 帧内轴值回中（10～12 ms），ack 恢复后续报') }
    )

    Draw-Poly $g @(@($mc, 0.66), @($mc, 0.84))
    for ($i = 0; $i -lt $boxes.Count; $i++) {
        $b = $boxes[$i]
        Draw-Box $g $mx $b.y $mw $b.h
        $lines = @(@{ t = $b.title; s = 9.0; b = $false })
        foreach ($t in $b.body) { $lines += @{ t = $t; s = 7.5; b = $false } }
        Draw-Stack $g $mx $b.y $mw $b.h $lines 0.05
        if ($i -lt $boxes.Count - 1) {
            $y1 = $b.y + $b.h; $y2 = $boxes[$i + 1].y
            Draw-Poly $g @(@($mc, $y1), @($mc, $y2))
        }
    }

    # right column: body branch
    $rx0 = 9.50; $rw0 = 4.25; $rc = $rx0 + $rw0 / 2.0
    $b1 = @{ y = 0.84; h = 1.14; title = '体感支路（采样后分流）'; body = @('MPU6050 100 Hz → 互补滤波', 'α=0.02，τ≈0.5 s，独立成帧') }
    $b2 = @{ y = 2.18; h = 1.46; title = '姿态判定与限制'; body = @('倾斜：±30° 饱和，死区 6°', '甩动：阈值 120 °/s', '超出区间只输出饱和标志') }
    $b3 = @{ y = 3.84; h = 1.26; title = '0xAA 帧（6 B，10 帧/s）'; body = @('俯仰·横滚·角速度模·状态位', '不并入主数据帧与死区映射') }
    foreach ($b in @($b1, $b2, $b3)) {
        Draw-Box $g $rx0 $b.y $rw0 $b.h
        $lines = @(@{ t = $b.title; s = 8.8; b = $false })
        foreach ($t in $b.body) { $lines += @{ t = $t; s = 7.3; b = $false } }
        Draw-Stack $g $rx0 $b.y $rw0 $b.h $lines 0.04
    }
    Draw-Poly $g @(@(($mx + $mw), 1.28), @($rx0, 1.28))
    Draw-Poly $g @(@($rc, 1.98), @($rc, 2.18))
    Draw-Poly $g @(@($rc, 3.64), @($rc, 3.84))

    # calibration dashed box
    $cal = @{ y = 5.24; h = 2.42; title = '校准与参数（独立模式）'; body = @(
        '上电初值：首次上电 20 次平均',
        '一键校准：零点＋正/负端点极值',
        '上位机 / 移动端分步引导',
        '写入 NVS 双槽（cfgA/cfgB）',
        '参数供 ③ 死区圆心与 ④ 映射') }
    Draw-Box $g $rx0 $cal.y $rw0 $cal.h $true
    $lines = @(@{ t = $cal.title; s = 8.8; b = $false })
    foreach ($t in $cal.body) { $lines += @{ t = $t; s = 7.3; b = $false } }
    Draw-Stack $g $rx0 $cal.y $rw0 $cal.h $lines 0.06
    Draw-Poly $g @(@(9.50, 5.60), @(($mx + $mw), 5.60)) $true

    # note
    Draw-Stack $g 9.50 7.72 4.25 0.80 @(
        @{ t = '注：②～⑦ 为 5 ms 周期主链；'; s = 7.1; b = $false },
        @{ t = '体感采样后分流，单独成帧。'; s = 7.1; b = $false }) 0.02

    Save-Fig $fig 'new_fig3.png'
}

Make-Fig21
Make-Fig23

