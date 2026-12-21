$ErrorActionPreference = 'Continue'
$env:JAVA_HOME = 'D:\QT\jdk-21.0.13+9'
$env:ANDROID_SDK_ROOT = 'D:\QT'; $env:ANDROID_HOME = 'D:\QT'
$env:ANDROID_NDK_ROOT = 'D:\QT\ndk\27.2.12479018'
$env:GRADLE_USER_HOME = 'D:\gradle'
$env:Path = 'D:\QT\6.10.3\mingw_64\bin;D:\QT\jdk-21.0.13+9\bin;D:\QT\platform-tools;D:\Tools\cmake\bin;D:\Tools\ninja;' + $env:Path
& 'D:\QT\6.10.3\android_arm64_v8a\bin\qt-cmake.bat' -S 'D:\DWGC\android\DWGC_Mobile' -B 'D:\DWGC\android\build-android' -G Ninja -DCMAKE_BUILD_TYPE=Release -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-26 -DQT_HOST_PATH='D:\QT\6.10.3\mingw_64' *> 'D:\DWGC\_t\app_v019_android_cfg.log'
"configure exit=$LASTEXITCODE" | Out-File 'D:\DWGC\_t\app_v019_android_cfg.done' -Encoding utf8
& 'D:\Tools\cmake\bin\cmake.exe' --build 'D:\DWGC\android\build-android' --target apk *> 'D:\DWGC\_t\app_v019_android_build.log'
"build exit=$LASTEXITCODE" | Out-File 'D:\DWGC\_t\app_v019_android_build.done' -Encoding utf8
Get-ChildItem 'D:\DWGC\android\build-android\android-build\build\outputs\apk\release' -ErrorAction SilentlyContinue | Select-Object Name, Length, LastWriteTime | Out-File 'D:\DWGC\_t\app_v019_android_apk.txt' -Encoding utf8