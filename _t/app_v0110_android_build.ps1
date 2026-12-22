# DWGC 手机端 v0.1.10：重新构建 arm64 APK → zipalign → 签名 → 校验 → 导出 badging
# 兼容 Windows PowerShell 5.1 / PowerShell 7
$ErrorActionPreference = 'Continue'
$logDir = 'D:\DWGC\_audit\app_v0110'
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }
$env:JAVA_HOME = 'D:\QT\jdk-21.0.13+9'
$env:ANDROID_SDK_ROOT = 'D:\QT'; $env:ANDROID_HOME = 'D:\QT'
$env:ANDROID_NDK_ROOT = 'D:\QT\ndk\27.2.12479018'
$env:GRADLE_USER_HOME = 'D:\gradle'
$env:Path = 'D:\QT\6.10.3\mingw_64\bin;D:\QT\jdk-21.0.13+9\bin;D:\QT\platform-tools;D:\Tools\cmake\bin;D:\Tools\ninja;' + $env:Path

if (Test-Path "$logDir\done") { Remove-Item "$logDir\done" -Force }
$status = "$logDir\status.txt"

& 'D:\QT\6.10.3\android_arm64_v8a\bin\qt-cmake.bat' -S 'D:\DWGC\android\DWGC_Mobile' -B 'D:\DWGC\android\build-android' -G Ninja -DCMAKE_BUILD_TYPE=Release -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-26 -DQT_HOST_PATH='D:\QT\6.10.3\mingw_64' *> "$logDir\cfg.log"
"configure exit=$LASTEXITCODE" | Out-File $status -Encoding utf8

& 'D:\Tools\cmake\bin\cmake.exe' --build 'D:\DWGC\android\build-android' --target apk *> "$logDir\build.log"
$buildExit = $LASTEXITCODE
"build exit=$buildExit" | Out-File $status -Encoding utf8 -Append

$unsigned = 'D:\DWGC\android\build-android\android-build\build\outputs\apk\release\android-build-release-unsigned.apk'
$aligned  = 'D:\DWGC\android\dist\DWGC_Mobile_v0.1.10_aligned.apk'
$final    = 'D:\DWGC\android\dist\DWGC_Mobile_v0.1.10.apk'

if ($buildExit -eq 0 -and (Test-Path $unsigned)) {
  & 'D:\QT\build-tools\36.0.0\zipalign.exe' -f -p 4 $unsigned $aligned *> "$logDir\align.log"
  "zipalign exit=$LASTEXITCODE" | Out-File $status -Encoding utf8 -Append

  & 'D:\QT\build-tools\36.0.0\apksigner.bat' sign --ks 'D:\DWGC\android\dwgc-debug.keystore' --ks-key-alias dwgc --ks-pass pass:dwgc123456 --key-pass pass:dwgc123456 --out $final $aligned *> "$logDir\sign.log"
  "sign exit=$LASTEXITCODE" | Out-File $status -Encoding utf8 -Append

  & 'D:\QT\build-tools\36.0.0\apksigner.bat' verify --verbose --print-certs $final *> "$logDir\verify.log"
  "verify exit=$LASTEXITCODE" | Out-File $status -Encoding utf8 -Append

  & 'D:\QT\build-tools\36.0.0\aapt2.exe' dump badging $final *> "$logDir\badging.txt"

  $fi = Get-Item $final
  $hash = (Get-FileHash $final -Algorithm SHA256).Hash
  "final=$($fi.Length) B  SHA256=$hash" | Out-File $status -Encoding utf8 -Append
} else {
  "BUILD FAILED or unsigned APK missing" | Out-File $status -Encoding utf8 -Append
}
'DONE' | Out-File "$logDir\done" -Encoding utf8