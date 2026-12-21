# DWGC 手机端启动图标：导出候选 JPEG、生成预览拼图、生成 Android mipmap 资源（Adaptive + 传统）
# 兼容 Windows PowerShell 5.1 / PowerShell 7
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

$rawDir   = 'D:\DWGC\_t\icons_raw'
$outDir   = 'D:\DWGC\android\icon'
$resDir   = 'D:\DWGC\android\DWGC_Mobile\android\res'
$chosen   = 'D'                       # 打进 APK 的候选（12-21 用户选定：D 双摇杆）
# 深底候选的自适应前景参数：底色取四角均值；前景原图缩放比例按“徽标半宽 ≤ 31% 画布”计算（A: 0.82；D: 内容半宽 0.398 → 0.74）
$cfg = @{
  'A' = @{ bg = '#0B111D'; fgScale = 0.82 }
  'C' = @{ bg = '#0B0F20'; fgScale = 0.80 }
  'D' = @{ bg = '#0E1424'; fgScale = 0.74 }
}
$bgColor  = [System.Drawing.ColorTranslator]::FromHtml($cfg[$chosen].bg)   # 候选 A 为 #0B111D，D 为 #0E1424
$fgScale  = [double]$cfg[$chosen].fgScale

New-Item -ItemType Directory -Force -Path $outDir | Out-Null

$names = @{
  'A' = @('DWGC_AppIcon_A_NeonD.jpg',            'A · 霓虹 D 徽标（沿用顶栏 D 徽标）')
  'B' = @('DWGC_AppIcon_B_GradientStick.jpg',    'B · 渐变摇杆（扁平商店风）')
  'C' = @('DWGC_AppIcon_C_GamepadD.jpg',         'C · 手柄 D 字（游戏感最强）')
  'D' = @('DWGC_AppIcon_D_DualStick.jpg',        'D · 双摇杆（功能直白）')
}

$jpegCodec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
$encParams = New-Object System.Drawing.Imaging.EncoderParameters(1)
$encParams.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]93)

function New-Canvas([int]$w, [int]$h) {
  $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.InterpolationMode  = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
  $g.PixelOffsetMode    = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
  $g.SmoothingMode      = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
  $g.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
  $g.TextRenderingHint  = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
  return @($bmp, $g)
}

function Get-RoundedPath([float]$x, [float]$y, [float]$w, [float]$h, [float]$r) {
  $p = New-Object System.Drawing.Drawing2D.GraphicsPath
  $d = $r * 2
  $p.AddArc($x, $y, $d, $d, 180, 90)
  $p.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
  $p.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90)
  $p.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
  $p.CloseFigure()
  return $p
}

function Save-Jpeg($bmp, [string]$path) {
  $bmp.Save($path, $jpegCodec, $encParams)
}

# ---------- 1. 候选图导出为 1024 JPEG ----------
foreach ($k in @('A', 'B', 'C', 'D')) {
  $src = [System.Drawing.Image]::FromFile((Join-Path $rawDir "cand_$k.png"))
  $c = New-Canvas 1024 1024
  $bmp = $c[0]; $g = $c[1]
  $g.Clear([System.Drawing.Color]::FromArgb(255, 10, 14, 22))
  $g.DrawImage($src, 0, 0, 1024, 1024)
  $dst = Join-Path $outDir $names[$k][0]
  Save-Jpeg $bmp $dst
  Write-Output ("JPEG  " + $names[$k][0] + "  " + (Get-Item $dst).Length + " B")
  $g.Dispose(); $bmp.Dispose(); $src.Dispose()
}

# ---------- 2. 预览拼图（按桌面圆角方形 / 圆形自适应遮罩 + 小尺寸缩略） ----------
$sheet = New-Canvas 1640 1320
$sb = $sheet[0]; $sg = $sheet[1]
$sg.Clear([System.Drawing.Color]::FromArgb(255, 10, 13, 20))
$titleFont = New-Object System.Drawing.Font('Microsoft YaHei', 26, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$labelFont = New-Object System.Drawing.Font('Microsoft YaHei', 24, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$smallFont = New-Object System.Drawing.Font('Microsoft YaHei', 16, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
$white = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::White)
$muted = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 150, 162, 180))
$sg.DrawString('DWGC 摇杆 · 应用启动图标候选（1:1，1024×1024）', $titleFont, $white, 36, 24)
$sg.DrawString('每种候选同时给出：圆角方形遮罩（多数国产桌面）｜ 圆形遮罩 ｜ 64px / 44px 桌面缩略', $smallFont, $muted, 38, 70)

function Draw-CenterCrop($g, $src, [float]$cx, [float]$cy, [float]$size) {
  $r = New-Object System.Drawing.RectangleF(($cx - $size / 2), ($cy - $size / 2), $size, $size)
  $g.DrawImage($src, $r)
}

$idx = 0
foreach ($k in @('A', 'B', 'C', 'D')) {
  $col = $idx % 2; $row = [Math]::Floor($idx / 2)
  $cellX = 30 + $col * 800; $cellY = 110 + $row * 595
  # 卡片底
  $cardPath = Get-RoundedPath $cellX $cellY 770 565 28
  $cardBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 19, 25, 37))
  $sg.FillPath($cardBrush, $cardPath)
  $sg.DrawString($names[$k][1], $labelFont, $white, ($cellX + 30), ($cellY + 22))

  $src = [System.Drawing.Image]::FromFile((Join-Path $rawDir "cand_$k.png"))
  # 圆角方形 300
  $sqPath = Get-RoundedPath ($cellX + 40) ($cellY + 120) 300 300 66
  $sg.SetClip($sqPath)
  Draw-CenterCrop $sg $src ($cellX + 190) ($cellY + 270) 300
  $sg.ResetClip()
  # 圆形 300
  $circ = New-Object System.Drawing.Drawing2D.GraphicsPath
  $circ.AddEllipse(($cellX + 390), ($cellY + 120), 300, 300)
  $sg.SetClip($circ)
  Draw-CenterCrop $sg $src ($cellX + 540) ($cellY + 270) 300
  $sg.ResetClip()
  # 小尺寸：浅底条 + 深底条
  $lightBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 236, 240, 246))
  $sg.FillRectangle($lightBrush, ($cellX + 40), ($cellY + 455), 300, 86)
  $sq64 = Get-RoundedPath ($cellX + 62) ($cellY + 466) 64 64 15
  $sg.SetClip($sq64); Draw-CenterCrop $sg $src ($cellX + 94) ($cellY + 498) 64; $sg.ResetClip()
  $cc64 = New-Object System.Drawing.Drawing2D.GraphicsPath; $cc64.AddEllipse(($cellX + 150), ($cellY + 466), 64, 64)
  $sg.SetClip($cc64); Draw-CenterCrop $sg $src ($cellX + 182) ($cellY + 498) 64; $sg.ResetClip()
  $sq44 = Get-RoundedPath ($cellX + 240) ($cellY + 476) 44 44 10
  $sg.SetClip($sq44); Draw-CenterCrop $sg $src ($cellX + 262) ($cellY + 498) 44; $sg.ResetClip()
  $cc44 = New-Object System.Drawing.Drawing2D.GraphicsPath; $cc44.AddEllipse(($cellX + 304), ($cellY + 476), 44, 44)
  $sg.SetClip($cc44); Draw-CenterCrop $sg $src ($cellX + 326) ($cellY + 498) 44; $sg.ResetClip()
  $sg.DrawString('64 / 44 px 实际桌面大小', $smallFont, $muted, ($cellX + 360), ($cellY + 488))
  $src.Dispose()
  $idx++
}
$sheetPath = Join-Path $outDir 'DWGC_AppIcon_Previews.jpg'
Save-Jpeg $sb $sheetPath
Write-Output ("JPEG  DWGC_AppIcon_Previews.jpg  " + (Get-Item $sheetPath).Length + " B")
$sg.Dispose(); $sb.Dispose()

# ---------- 3. Android 启动图标资源（候选 A，Adaptive + 传统） ----------
$densities = @{ 'mdpi' = 1; 'hdpi' = 1.5; 'xhdpi' = 2; 'xxhdpi' = 3; 'xxxhdpi' = 4 }
foreach ($d in $densities.Keys) {
  New-Item -ItemType Directory -Force -Path (Join-Path $resDir "mipmap-$d") | Out-Null
}
New-Item -ItemType Directory -Force -Path (Join-Path $resDir 'mipmap-anydpi-v26') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $resDir 'values') | Out-Null

$art = [System.Drawing.Image]::FromFile((Join-Path $rawDir "cand_$chosen.png"))
$attrs = New-Object System.Drawing.Imaging.ImageAttributes
$attrs.SetWrapMode([System.Drawing.Drawing2D.WrapMode]::TileFlipXY)

foreach ($d in $densities.Keys) {
  $scale = [double]$densities[$d]
  $dir = Join-Path $resDir "mipmap-$d"

  # (a) 传统圆角方形图标 48dp（透明角）
  $s = [int][Math]::Round(48 * $scale)
  $c = New-Canvas $s $s; $bmp = $c[0]; $g = $c[1]
  $g.Clear([System.Drawing.Color]::Transparent)
  $p = Get-RoundedPath 0 0 $s $s ($s * 0.225)
  $g.SetClip($p)
  $g.DrawImage($art, (New-Object System.Drawing.Rectangle(0, 0, $s, $s)), 0, 0, $art.Width, $art.Height, [System.Drawing.GraphicsUnit]::Pixel, $attrs)
  $g.ResetClip()
  $bmp.Save((Join-Path $dir 'ic_launcher.png'), [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()

  # (b) 传统圆形图标 48dp
  $c = New-Canvas $s $s; $bmp = $c[0]; $g = $c[1]
  $g.Clear([System.Drawing.Color]::Transparent)
  $cp = New-Object System.Drawing.Drawing2D.GraphicsPath; $cp.AddEllipse(0, 0, $s, $s)
  $g.SetClip($cp)
  $g.DrawImage($art, (New-Object System.Drawing.Rectangle(0, 0, $s, $s)), 0, 0, $art.Width, $art.Height, [System.Drawing.GraphicsUnit]::Pixel, $attrs)
  $g.ResetClip()
  $bmp.Save((Join-Path $dir 'ic_launcher_round.png'), [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()

  # (c) 自适应前景 108dp：原图按 fgScale 缩放居中铺在同色深底上，徽标落在 66dp 安全区内
  $fs = [int][Math]::Round(108 * $scale)
  $inner = [int][Math]::Round($fs * $fgScale)
  $off = [int][Math]::Round(($fs - $inner) / 2)
  $c = New-Canvas $fs $fs; $bmp = $c[0]; $g = $c[1]
  $g.Clear($bgColor)
  $g.DrawImage($art, (New-Object System.Drawing.Rectangle($off, $off, $inner, $inner)), 0, 0, $art.Width, $art.Height, [System.Drawing.GraphicsUnit]::Pixel, $attrs)
  $bmp.Save((Join-Path $dir 'ic_launcher_foreground.png'), [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
  Write-Output ("mipmap-$d  legacy=$s  foreground=$fs  inner=$inner  offset=$off")
}
$art.Dispose()

# (d) XML 资源
$bgHex = $cfg[$chosen].bg.TrimStart('#').ToUpper()
$bgXml = @"
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="ic_launcher_background">#$bgHex</color>
</resources>
"@
[System.IO.File]::WriteAllText((Join-Path $resDir 'values\ic_launcher_background.xml'), $bgXml, (New-Object System.Text.UTF8Encoding($false)))

$adaptiveXml = @'
<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_background" />
    <foreground android:drawable="@mipmap/ic_launcher_foreground" />
</adaptive-icon>
'@
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText((Join-Path $resDir 'mipmap-anydpi-v26\ic_launcher.xml'), $adaptiveXml, $utf8NoBom)
[System.IO.File]::WriteAllText((Join-Path $resDir 'mipmap-anydpi-v26\ic_launcher_round.xml'), $adaptiveXml, $utf8NoBom)
# ---------- 4. 自适应遮罩模拟（用真实前景 PNG，可见区取画布中心 72/108；输出 JPEG） ----------
$fgImg = [System.Drawing.Image]::FromFile((Join-Path $resDir 'mipmap-xxxhdpi\ic_launcher_foreground.png'))
$sim = New-Canvas 1000 520
$simB = $sim[0]; $simG = $sim[1]
$simG.Clear([System.Drawing.Color]::FromArgb(255, 20, 26, 38))
$cw = [int](432 * 72 / 108); $sx = [int]((432 - $cw) / 2)
foreach ($i in 0..1) {
  $size = 420; $x0 = 50 + $i * 480; $y0 = 50
  if ($i -eq 0) { $p = Get-RoundedPath $x0 $y0 $size $size ($size * 0.225) }
  else { $p = New-Object System.Drawing.Drawing2D.GraphicsPath; $p.AddEllipse($x0, $y0, $size, $size) }
  $simG.SetClip($p)
  $dstRect = New-Object System.Drawing.Rectangle($x0, $y0, $size, $size)
  $simG.DrawImage($fgImg, $dstRect, $sx, $sx, $cw, $cw, [System.Drawing.GraphicsUnit]::Pixel)
  $simG.ResetClip()
}
$simPath = 'D:\DWGC\_t\icon_adaptive_check.jpg'
Save-Jpeg $simB $simPath
Write-Output ("JPEG  icon_adaptive_check.jpg  " + (Get-Item $simPath).Length + " B")
$simG.Dispose(); $simB.Dispose(); $fgImg.Dispose()
Write-Output 'DONE make_icons_v019'