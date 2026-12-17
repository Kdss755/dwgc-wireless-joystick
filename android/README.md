# DWGC 手机端（Qt for Android / QML）

任务书 2(4) 的第三件交付物：手机通过 Wi-Fi 连到摇杆的 `DWGC-AP`，实时看轴值，并读写死区、输出模式、四套档案。

## 1. 功能

| 区域 | 内容 |
|---|---|
| 连接 | 启动即自动向 `192.168.4.1:4210` 握手；顶部红/绿点表示链路；显示 RTT |
| 实时输入 | 左右摇杆圆盘、扳机双向条、按键字节 |
| 设备参数 | 摇杆死区 10–400 mV（写入 NVS）、输出模式 双模/HID/UDP、四套档案切换、固件版本、供电轨电压 |
| 日志 | 握手、超时、参数被拒等事件，保留最近 80 行 |
| RTT 统计（v0.1.1） | 每个 0xA8→0xA9 样本自动入表；连接卡显示 `n / min / P50 / P95 / max`，P95>200 变橙；「导出」写 `m32_rtt.csv`（优先 `/storage/emulated/0/Android/media/com.dwgc.mobile/`，失败退回应用私有目录），「清零」重新计数 |
| 刷新与功耗（v0.1.2） | 0xA5 入站 100 Hz 但通知 QML 合并到最多 25 Hz（40 ms 单次定时器），去掉摇杆圆点动画 → 界面跟手；Android 启动即 `FLAG_KEEP_SCREEN_ON` 常亮；0xA6 仅在 mode/rail 变化时通知 |
| 死区滑条（v0.1.2 / 修复 v0.1.4） | 可调范围标注「10–400 mV」；拖动时只改本地点值，「应用」仅在未应用且有连接时可点。**v0.1.4 修复回弹**：按住滑条或 `dzPending` 未应用时，5 s 全量回读不再覆盖滑条；点“应用”先清 pending 再写，切档案清 pending 并同步 |

界面为竖屏单列滚动，窗口取 `min(400, Screen.width) × min(860, Screen.height)`；Android 上即手机屏宽，桌面调试时 400×860。

## 2. 目录

```
android/
├─ DWGC_Mobile/          Qt Quick 工程（CMake）
│  ├─ CMakeLists.txt
│  ├─ main.cpp
│  ├─ udpclient.h/.cpp   UDP 协议与状态机
│  └─ Main.qml           界面
├─ build-desktop/        MinGW 桌面构建目录
├─ build-android/        arm64-v8a 构建目录
├─ build-android-x86_64/ x86_64 模拟器验证目录
└─ dist/                 已签名 APK
```

## 3. 构建

工具链（本机已装好，全部在 D 盘）：

| 项 | 路径 |
|---|---|
| Qt | `D:\QT\6.10.3\android_arm64_v8a` |
| 主机 Qt | `D:\QT\6.10.3\mingw_64` |
| Android SDK | `D:\QT`（build-tools 36.0.0 / platforms android-36 / platform-tools） |
| NDK | `D:\QT\ndk\27.2.12479018` |
| JDK | `D:\QT\jdk-21.0.13+9` |
| CMake / Ninja | `D:\Tools\cmake` / `D:\Tools\ninja` |
| Gradle | `D:\QT\gradle-8.14.3`，`GRADLE_USER_HOME=D:\gradle` |

arm64 APK：

```powershell
$env:JAVA_HOME='D:\QT\jdk-21.0.13+9'
$env:ANDROID_SDK_ROOT='D:\QT'; $env:ANDROID_HOME='D:\QT'
$env:ANDROID_NDK_ROOT='D:\QT\ndk\27.2.12479018'
$env:GRADLE_USER_HOME='D:\gradle'
$env:Path='D:\QT\6.10.3\mingw_64\bin;D:\QT\jdk-21.0.13+9\bin;D:\QT\platform-tools;D:\Tools\cmake\bin;D:\Tools\ninja;'+$env:Path

& 'D:\QT\6.10.3\android_arm64_v8a\bin\qt-cmake.bat' `
  -S 'D:\DWGC\android\DWGC_Mobile' -B 'D:\DWGC\android\build-android' `
  -G Ninja -DCMAKE_BUILD_TYPE=Release -DANDROID_ABI=arm64-v8a `
  -DANDROID_PLATFORM=android-26 -DQT_HOST_PATH='D:\QT\6.10.3\mingw_64'

& 'D:\Tools\cmake\bin\cmake.exe' --build 'D:\DWGC\android\build-android' --target apk
```

产物：`build-android/android-build/appDWGC_Mobile.apk`（未签名）→ `zipalign` → `apksigner` 用 `android/dwgc-debug.keystore` 签成 `dist/DWGC_Mobile_v0.1.6.apk`（v0.1.6：状态翻转 `DWGC_STATE` 日志、看门狗阈值 1.2 s；v0.1.5：50 ms 独立看门狗、阈值 1.3 s；v0.1.4：死区滑条不被 5 s 回读拉回；v0.1.3：修「档案读回包→refresh」自激刷新循环；v0.1.2：界面 25 Hz 节流、死区滑条范围提示、切档案自动重读、常亮屏；v0.1.1：RTT 统计与 CSV 导出；v0.1.0 首版）。

桌面调试把 `qt-cmake.bat` 换成 `D:\QT\6.10.3\mingw_64\bin\qt-cmake.bat`，去掉 `-DANDROID_*` 与 `-DQT_HOST_PATH`。

## 4. 协议

端口统一 `4210`，按首字节分流：

| magic | 方向 | 长度 | 含义 |
|---|---|---|---|
| `0xA5` | 设备→手机 | 16 B | 主数据帧：x/y/x2/y2/trig/buttons/vbat |
| `0xA6` | 设备→手机 | 16 B | 心跳：uptime/rail_mv/bat_low/mode/clients |
| `0xA7` | 手机→设备 | 2 B | 心跳应答 `{A7,01}`，固件用它判链路 |
| `0xA8` | 手机→设备 | 8 B | 参数请求：`A8 seq cmd field valL valH 0 0` |
| `0xA9` | 设备→手机 | 8 B | 参数应答：`A9 seq field valL valH result 0 0` |

`cmd`：0 读、1 写。`field`：1 死区 mV、2 输出模式、3 供电轨 mV、4 当前档案、6 固件版本（v0.9.48 为 `9*100+48=948`）。`result`：0 成功、1 字段不存在、2 值越界、3 档案为空。

手机每 1 s 读一次版本（兼作保活与 RTT），每 5 s 全量刷新；固件收到任意客户端包后记住其 IP/端口 5 s，把 `0xA5/0xA6` 额外补发一份，因此手机与电脑上位机可以同时在线。

## 5. 使用

1. 给板子烧 v0.9.48（或 ≥v0.9.38，含 `0xA8/0xA9`；当前验收基线 v0.9.48 / ch11 / `ONENET_ENABLE=0`）。
2. 手机 Wi-Fi 连 `DWGC-AP`（默认密码见 `docs/接线表.md`）。
3. 安装 `dist/DWGC_Mobile_v0.1.6.apk`，打开即自动连接。
4. 若一直“等待设备…”，先动一下摇杆/按键：固件无操作 30 s 进待机、停发 0xA5/0xA6，但 0xA8 参数仍会应答；做 T11 长测时先在串口发 `s` 关待机（`# idle: off`）。仍连不上再关移动数据：Android 在 Wi‑Fi 无外网时可能把 UDP 切到蜂窝。
5. 死区“应用”会写 NVS；频繁拖动只在松手后点一次，不要连续拖。
6. 测 RTT：先「清零」（v0.1.2 起自动亮屏，不要切后台），测完点「导出」；文件在 `Android/media/com.dwgc.mobile/m32_rtt.csv`（列 `idx,t_s,rtt_ms`），日志会回显实际路径。

## 6. 已知限制

- 当前 APK 用调试证书签名，仅用于课设安装；上架需换正式 keystore。
- 手机端只做参数与监视，不含体感 0xAA 帧的 3D 显示。
- 四套档案的“空槽”会返回 `result=3`，界面日志提示“参数4 被拒绝（code=3）”，参数不动；注意固件会把 `g_profIdx` 指向该空槽，所以界面高亮/串口 `P` 的 `current` 可能到空槽，切回有内容的槽或串口 `S` 即可恢复。
- 「应用」死区/模式后：App 先收到 `result=0`，固件（v0.9.39 起）会把修改同时写回当前命名档案槽并 `saveParams()` 落 NVS；旧固件（v0.9.38）只改当前值、不写档案槽，切走再切回旧值会回来，且 App 切档案后重读会显示旧值——必须烧 v0.9.39 才有「自定义随便调并保留」的效果。