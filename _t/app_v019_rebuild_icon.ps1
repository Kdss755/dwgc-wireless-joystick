# DWGC 手机端 v0.1.9 补启动图标：重新构建 arm64 APK → zipalign → 签名 → 校验 → 导出 badging
# 兼容 Windows PowerShell 5.1 / PowerShell 7
$ErrorActionPreference = 'Continue'
$t = 'D:\DWGC\_t'
$env:JAVA_HOME = 'D:\QT\jdk-21.0.13+9'
$env:ANDROID_SDK_ROOT = 'D:\QT'; $env:ANDROID_HOME = 'D:\QT'
$env:ANDROID_NDK_ROOT = 'D:\QT\ndk\27.2.12479018'
$env:GRADLE_USER_HOME = 'D:\gradle'
$env:Path = 'D:\QT\6.10.3\mingw_64\bin;D:\QT\jdk-21.0.13+9\bin;D:\QT\platform-tools;D:\Tools\cmake\bin;D:\Tools\ninja;' + $env:Path

if (Test-Path "$t\app_v019_icon.done") { Remove-Item "$t\app_v019_icon.done" -Force }

& 'D:\QT\6.10.3\android_arm64_v8a\bin\qt-cmake.bat' -S 'D:\DWGC\android\DWGC_Mobile' -B 'D:\DWGC\android\build-android' -G Ninja -DCMAKE_BUILD_TYPE=Release -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-26 -DQT_HOST_PATH='D:\QT\6.10.3\mingw_64' *> "$t\app_v019_icon_cfg.log"
"configure exit=$LASTEXITCODE" | Out-File "$t\app_v019_icon.status" -Encoding utf8

& 'D:\Tools\cmake\bin\cmake.exe' --build 'D:\DWGC\android\build-android' --target apk *> "$t\app_v019_icon_build.log"
$buildExit = $LASTEXITCODE
"build exit=$buildExit" | Out-File "$t\app_v019_icon.status" -Encoding utf8 -Append

$unsigned = 'D:\DWGC\android\build-android\android-build\build\outputs\apk\release\android-build-release-unsigned.apk'
$aligned  = 'D:\DWGC\android\dist\DWGC_Mobile_v0.1.9_aligned.apk'
$final    = 'D:\DWGC\android\dist\DWGC_Mobile_v0.1.9.apk'

if ($buildExit -eq 0 -and (Test-Path $unsigned)) {
  & 'D:\QT\build-tools\36.0.0\zipalign.exe' -f -p 4 $unsigned $aligned *> "$t\app_v019_icon_align.log"
  "zipalign exit=$LASTEXITCODE" | Out-File "$t\app_v019_icon.status" -Encoding utf8 -Append

  & 'D:\QT\build-tools\36.0.0\apksigner.bat' sign --ks 'D:\DWGC\android\dwgc-debug.keystore' --ks-key-alias dwgc --ks-pass pass:dwgc123456 --key-pass pass:dwgc123456 --out $final $aligned *> "$t\app_v019_icon_sign.log"
  "sign exit=$LASTEXITCODE" | Out-File "$t\app_v019_icon.status" -Encoding utf8 -Append

  & 'D:\QT\build-tools\36.0.0\apksigner.bat' verify --verbose --print-certs $final *> "$t\app_v019_icon_verify.log"
  "verify exit=$LASTEXITCODE" | Out-File "$t\app_v019_icon.status" -Encoding utf8 -Append

  & 'D:\QT\build-tools\36.0.0\aapt2.exe' dump badging $final *> "$t\app_v019_icon_badging.txt"

  # APK 内图标资源清单
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $zip = [System.IO.Compression.ZipFile]::OpenRead($final)
  $rows = $zip.Entries | Where-Object { $_.FullName -match 'mipmap|ic_launcher' } | ForEach-Object { "{0}  {1} B" -f $_.FullName, $_.Length }
  $zip.Dispose()
  $rows | Out-File "$t\app_v019_icon_apk_entries.txt" -Encoding utf8

  $fi = Get-Item $final
  $hash = (Get-FileHash $final -Algorithm SHA256).Hash
  "final=$($fi.Length) B  SHA256=$hash" | Out-File "$t\app_v019_icon.status" -Encoding utf8 -Append
} else {
  "BUILD FAILED or unsigned APK missing" | Out-File "$t\app_v019_icon.status" -Encoding utf8 -Append
}
'DONE' | Out-File "$t\app_v019_icon.done" -Encoding utf8