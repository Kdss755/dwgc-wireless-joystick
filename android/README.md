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
| 配置备份/恢复（v0.1.7） | 把四套档案（各 92 B `ParamBlob`，含零点/量程/死区/曲线/模式）按槽读回并写成 `Android/media/com.dwgc.mobile/dwgc_backup.json`（`schema=dwgc.backup.v1`、`profiles.p1..p4` 为 184 位 hex 或 null、`activeProfile`）；恢复时逐槽写回 p1..p4 并自动切回备份时的档案号。走 `0xAB` 请求 / `0xAC` 应答 |
| 校准引导（v0.1.7） | 三步向导：①松手回中看五路 raw mV（250 ms 轮询 field 11..15）→ ②发送 field 10 val=1 清极值，按提示扫满左右摇杆和扳机 → ③回中后发送 val=2 一键校准（等价串口 `c`），也可选「仅重取中位」（val=3，等价 `z`）。设备拒绝（原始中位不合理）时给出提示并留在当前步骤 |
| 固件升级（v0.1.7） | 纯 AP 本地 HTTP OTA：列出 `Android/media/com.dwgc.mobile/*.bin`（可放多个，下拉框选定），选中后经 `QHttpMultiPart` POST 到 `http://192.168.4.1/api/ota?size=…&crc32=…`；上传过程显示进度，设备校验长度/CRC32 通过后才切分区重启；Android 清单显式 `usesCleartextTraffic=true` 允许本地 HTTP |
| 旧固件 OTA 防护（v0.1.8） | 本地 `/api/ota` 是固件 v0.9.50 才有的接口。当前板子固件 `< 950`（例如从 v0.9.50 降到 v0.9.49）时，升级卡显示橙色警告并禁用「开始升级」，C++ 侧也拦截并提示「请先用 USB 烧录 v0.9.50+」；避免误以为目录放两个包冲突 |

界面为竖屏单列滚动，窗口取 `min(400, Screen.width) × min(860, Screen.height)`；Android 上即手机屏宽，桌面调试时 400×860。

## 2. 目录

```
android/
├─ DWGC_Mobile/          Qt Quick 工程（CMake）
│  ├─ CMakeLists.txt
│  ├─ android/AndroidManifest.xml   自定义清单（v0.1.7：usesCleartextTraffic=true）
│  ├─ main.cpp
│  ├─ udpclient.h/.cpp   UDP 协议、配置备份/恢复、校准与 HTTP OTA 状态机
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

产物：`build-android/android-build/build/outputs/apk/release/android-build-release-unsigned.apk`（未签名）→ `zipalign -f -p 4` → `apksigner` 用 `android/dwgc-debug.keystore`（alias `dwgc`）签成 `dist/DWGC_Mobile_v0.1.8.apk`。版本记录：**v0.1.8：旧固件（<950）禁用本地 OTA + 橙色提示需 USB 烧回，C++ 侧同样拦截；**v0.1.7：三项功能（配置备份/恢复 JSON、校准引导、纯 AP HTTP 固件升级）+ 首次连上立即补读参数 + `DWGC_LOCAL_PORT` 测试口；v0.1.6：状态翻转 `DWGC_STATE` 日志、看门狗阈值 1.2 s；v0.1.5：50 ms 独立看门狗、阈值 1.3 s；v0.1.4：死区滑条不被 5 s 回读拉回；v0.1.3：修「档案读回包→refresh」自激刷新循环；v0.1.2：界面 25 Hz 节流、死区滑条范围提示、切档案自动重读、常亮屏；v0.1.1：RTT 统计与 CSV 导出；v0.1.0 首版。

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
| `0xAB` | 手机→设备 | 5+len B | v0.9.50 整包档案请求：`AB seq op slot len [payload]`；op=1 读槽（payload 空），op=2 写槽（payload=92 B `ParamBlob`，固件复核 magic/ver/CRC16/合理性并写 pN 槽） |
| `0xAC` | 设备→手机 | 6+len B | `AC seq op slot status len [payload]`；status：0 成功、1 包/CRC/版本不符、2 合理性失败、3 空槽、4 NVS 写失败、5 槽号越界 |

`cmd`：0 读、1 写。`field`：1 死区 mV、2 输出模式、3 供电轨 mV、4 当前档案、6 固件版本（v0.9.51 为 `951`，v0.9.50 为 `950`，v0.9.48 为 `948`）；**10 校准命令**（写：1 清极值、2 一键校准 `c`、3 只重取中位 `z`）；**11..15 只读实时 raw mV**（LX/LY/RX/RY/TRIG）。`result`：0 成功、1 字段不存在、2 值越界、3 档案为空、4 校准被拒/暂无采样。

手机每 1 s 读一次版本（兼作保活与 RTT），每 5 s 全量刷新；固件收到任意客户端包后记住其 IP/端口 5 s，把 `0xA5/0xA6` 额外补发一份，因此手机与电脑上位机可以同时在线。

HTTP OTA（纯 AP 固件 v0.9.50 起，仅在 `ONENET_ENABLE=0` 编译）：`GET /api/ota/status` 返回 JSON 状态；`POST /api/ota?size=<字节>&crc32=<十进制>&name=<文件名>`，`multipart/form-data` 文件字段名 `firmware`。固件边上传边写 inactive app 分区并累计 CRC32，响应前比对长度/CRC，失败 `Update.abort()` 保持原分区，成功 `Update.end(true)` 后 1.5 s 重启。

## 5. 使用

1. 给板子烧 **v0.9.51 纯 AP 版**（`firmware/_build_v0946/DWGC_Joystick_v0951.bin`，`ONENET_ENABLE=0`；已在 12-20 烧到当前板子并清空 otadata 确保从 app0 启动）。v0.9.50 起带 field 10/11..15、`0xAB/0xAC` 和 `/api/ota`；v0.9.51 修复校准引导五路 raw mV 因环形缓冲已消费而只偶发一路非 0 的 bug。OneNET 版 v0.9.49 不能用于这三项 App 功能。
2. 手机 Wi-Fi 连 `DWGC-AP`（默认密码见 `docs/接线表.md`）。
3. 安装 `dist/DWGC_Mobile_v0.1.8.apk`，打开即自动连接。首包应答会立刻补读当前档案/死区/模式。
4. 若一直“等待设备…”，先动一下摇杆/按键：固件无操作 30 s 进待机、停发 0xA5/0xA6，但 0xA8 参数仍会应答；做 T11 长测时先在串口发 `s` 关待机（`# idle: off`）。仍连不上再关移动数据：Android 在 Wi‑Fi 无外网时可能把 UDP 切到蜂窝。
5. 死区“应用”会写 NVS；频繁拖动只在松手后点一次，不要连续拖。
6. 测 RTT：先「清零」（v0.1.2 起自动亮屏，不要切后台），测完点「导出」；文件在 `Android/media/com.dwgc.mobile/m32_rtt.csv`（列 `idx,t_s,rtt_ms`），日志会回显实际路径。
7. 配置备份/恢复：连上后点「备份到 JSON」/「从 JSON 恢复」；文件固定在 `Android/media/com.dwgc.mobile/dwgc_backup.json`，无需存储权限。恢复只改 p1..p4 备份槽，随后自动切回 `activeProfile` 并刷新界面。
8. 校准引导：点「开始校准引导」按步骤 ①回中看 raw mV → ②清空极值后扫满双摇杆 + 扳机 → ③回中后「完成一键校准」（或「仅重取中位」）。固件返回值 0 才进入完成态；原始中位不合理会明示被拒，不会写坏标定。
9. 固件升级：先把 `.bin` 放到 `Android/media/com.dwgc.mobile/`，目录允许放**多个** `.bin`，点「刷新列表」后用下拉框选中要传的那个，再点两次「开始升级」确认。升级中设备停止遥测、App 会短暂红点，重启后约数秒自动回绿，顶部版本号应变为新版本。**只支持纯 AP 版 v0.9.50 及以上**；如果板子已经降到 v0.9.49（该版本没有 `/api/ota` 服务），App 会禁用升级并提示，必须用 USB（CH343 COM14 或原生口下载模式）烧回 v0.9.50+——**通过 App OTA 降到低版本后不能再用 App 升回来**。OneNET 固件仍用云端属性 OTA。

## 6. 已知限制

- 当前 APK 用调试证书签名，仅用于课设安装；上架需换正式 keystore。
- 手机端只做参数与监视，不含体感 0xAA 帧的 3D 显示。
- 固件升级的 `.bin` 通过应用私有媒体目录 `Android/media/com.dwgc.mobile/` 选取（系统文件选择器 + SAF `content://` 在当前 Qt 工程未接 JNI，故意不做）；目录可放多个 `.bin` 由下拉框选择。电脑端调试可用环境变量 `DWGC_FW_DIR` 指向任意固件目录。HTTP OTA 仅纯 AP 版 v0.9.50 起支持；OneNET 版用平台属性 OTA。**降级到 v0.9.49 后本地 OTA 服务消失，App 无法升回，需 USB 重烧**（实测 12-20；App v0.1.8 已加禁用与提示）。
- 配置备份 JSON 里的 92 B blob 由固件在恢复时复核 magic/version/CRC16/合理性；App 只检查长度 184 hex→92 B 与 schema。旧固件（<v0.9.50）不支持 `0xAB/0xAC`、field 10/11..15，会表现为备份/恢复超时或校准无响应，请先烧 v0.9.51。
- **12-20 真机测试记录**：配置备份/恢复通过；本地 OTA 从 v0.9.50 升到 v0.9.50（同版）成功、降到 v0.9.49 成功，但从 v0.9.49 经 App 升回失败——原因不是目录放两个 `.bin`，而是 v0.9.49 没有 `/api/ota` 服务；校准引导 raw mV 只有 LY=1650 其他为 0，根因是固件用 `g_wr != g_rd` 判“有无样本”，主循环发送遥测会把 `g_rd` 追平导致多数请求读空环；v0.9.51 改为 `copyLatestSample()`（只要 `g_wr != 0` 就取最近写入的一帧）；**用户 12-20 确认 APK v0.1.8 + 固件 v0.9.51 真机复测通过（校准五路 raw、校准命令及本地 OTA 均无问题）**。
- 桌面/模拟联调可用 `DWGC_LOCAL_PORT`（例如设为 `0`）让 App 监听临时本地端口，避免与同机模拟设备抢占 4210；Android 真机不设，默认监听 4210。
- 四套档案的“空槽”会返回 `result=3`，界面日志提示“参数4 被拒绝（code=3）”，参数不动；注意固件会把 `g_profIdx` 指向该空槽，所以界面高亮/串口 `P` 的 `current` 可能到空槽，切回有内容的槽或串口 `S` 即可恢复。
- 「应用」死区/模式后：App 先收到 `result=0`，固件（v0.9.39 起）会把修改同时写回当前命名档案槽并 `saveParams()` 落 NVS；旧固件（v0.9.38）只改当前值、不写档案槽，切走再切回旧值会回来，且 App 切档案后重读会显示旧值——必须烧 v0.9.39 才有「自定义随便调并保留」的效果。