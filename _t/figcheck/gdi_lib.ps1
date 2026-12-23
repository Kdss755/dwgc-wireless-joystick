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

function Draw-VText($g, [string]$text, $font, [double]$xRight, [double]$yStart) {
    $st = $g.Save()
    $g.TranslateTransform([float]($xRight * $script:pxcm), [float]($yStart * $script:pxcm))
    $g.RotateTransform(90)
    $sf = New-Object System.Drawing.StringFormat
    $sf.FormatFlags = [System.Drawing.StringFormatFlags]::NoWrap -bor [System.Drawing.StringFormatFlags]::NoClip
    $g.DrawString($text, $font, [System.Drawing.Brushes]::Black, [float]0, [float]0, $sf)
    $sf.Dispose()
    $g.Restore($st)
}

function Save-Fig($fig, [string]$name) {
    $path = Join-Path $script:outDir $name
    $fig.bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $fig.g.Dispose(); $fig.bmp.Dispose()
    Write-Host "saved $path"
}