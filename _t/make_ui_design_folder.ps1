# 归档 UI 设计到 D:\DWGC\android\ui-design\
# 1) 界面截图：桌面前端原始 PNG → 裁掉底部白色窗口边 → JPEG q93
# 2) 应用图标 / 宣传封面 / 说明文档：从 android/icon、android/cover 复制
# 兼容 Windows PowerShell 5.1 / PowerShell 7
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

$root   = 'D:\DWGC\android\ui-design'
$shotIn = 'D:\DWGC\_t'
$shotOut = Join-Path $root '01-界面截图'
$iconOut = Join-Path $root '02-应用启动图标'
$coverOut = Join-Path $root '03-宣传封面'
$specOut = Join-Path $root '04-设计规范'
foreach ($d in @($root, $shotOut, $iconOut, $coverOut, $specOut)) { New-Item -ItemType Directory -Force -Path $d | Out-Null }

$jpegCodec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
$encParams = New-Object System.Drawing.Imaging.EncoderParameters(1)
$encParams.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]93)

function Get-TrimmedBottom([System.Drawing.Bitmap]$bmp) {
  # 从最底行往上找，跳过窗口截屏残留的纯黑边（原始 PNG 底部约 23 px 全 0,0,0，App 自身底色为 11,17,25）
  for ($y = $bmp.Height - 1; $y -ge 0; $y--) {
    $blank = 0; $total = 0
    for ($x = 4; $x -lt $bmp.Width - 4; $x += 8) {
      $c = $bmp.GetPixel($x, $y); $total++
      if ([Math]::Max($c.R, [Math]::Max($c.G, $c.B)) -le 6) { $blank++ }
    }
    if (($blank / $total) -lt 0.95) { return ($y + 1) }
  }
  return $bmp.Height
}

$shots = @(
  @('app_v019_tab0.png',         '01_监控页_未连接.jpg'),
  @('app_v019_live_tab0.png',    '02_监控页_已连接_模拟设备.jpg'),
  @('app_v019_tab1.png',         '03_调参页_未连接.jpg'),
  @('app_v019_live_tab1.png',    '04_调参页_已连接_模拟设备.jpg'),
  @('app_v019_live_tools3.png',  '05_工具页_全收起_已连接.jpg'),
  @('app_v019_live_tools1b.png', '06_工具页_校准引导展开_已连接.jpg'),
  @('app_v019_tools2.png',       '07_工具页_配置备份恢复展开.jpg'),
  @('app_v019_live_tools3b.png', '08_工具页_固件升级展开_已连接.jpg'),
  @('app_v019_live_log.png',     '09_日志页_已连接.jpg'),
  @('app_v019_tab3.png',         '10_日志页_未连接.jpg')
)

foreach ($s in $shots) {
  $src = Join-Path $shotIn $s[0]
  $bmp = [System.Drawing.Bitmap]::new($src)
  $h = Get-TrimmedBottom $bmp
  $rect = New-Object System.Drawing.Rectangle(0, 0, $bmp.Width, $h)
  $crop = $bmp.Clone($rect, $bmp.PixelFormat)
  $dst = Join-Path $shotOut $s[1]
  $crop.Save($dst, $jpegCodec, $encParams)
  Write-Output ("SHOT  {0}  {1}x{2} (原 {3}x{4}, 裁掉底部 {5}px)  {6} B" -f $s[1], $crop.Width, $crop.Height, $bmp.Width, $bmp.Height, ($bmp.Height - $h), (Get-Item $dst).Length)
  $crop.Dispose(); $bmp.Dispose()
}

# 应用启动图标
Copy-Item 'D:\DWGC\android\icon\*.jpg' $iconOut -Force
Copy-Item 'D:\DWGC\android\icon\图标说明.md' $iconOut -Force
Copy-Item 'D:\DWGC\_t\icon_adaptive_check.jpg' (Join-Path $iconOut 'DWGC_AppIcon_D_AdaptiveMask.jpg') -Force

# 宣传封面
foreach ($n in @('DWGC_App_Cover_Main_9x16.jpg', 'DWGC_App_Cover_PPT_16x9.jpg', 'DWGC_App_Cover_Square_1x1.jpg', 'DWGC_App_Cover_Func_9x16.jpg', '封面与UI改版说明_v019.md')) {
  Copy-Item (Join-Path 'D:\DWGC\android\cover' $n) $coverOut -Force
}

Write-Output '--- tree:'
Get-ChildItem $root -Recurse -File | ForEach-Object { "{0}  {1} B" -f $_.FullName.Substring($root.Length + 1), $_.Length }
Write-Output 'DONE make_ui_design_folder'