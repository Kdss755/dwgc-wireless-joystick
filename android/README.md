# DWGC 手机端（Qt for Android / QML）

任务书 2(4) 的第三件交付物：手机通过 Wi-Fi 连到摇杆的 `DWGC-AP`，实时看轴值，并读写死区、输出模式、四套档案。

## 1. 功能

| 区域 | 内容 |
|---|---|
| 连接 | 启动即自动向 `192.168.4.1:4210` 握手；顶部红/绿点表示链路；显示 RTT |
| 实时输入 | 左右摇杆圆盘、扳机双向条（±1000 满量程，每侧占整条一半；v0.1.10 修复 abs(trig)>500 冲出显示槽）、按键字节 |
| 设备参数 | 摇杆死区 29–145 mV（2%–10%，写入 NVS；App 滑条 v0.1.10 起与固件 v0.9.56 同口径，v0.1.9 及以前为 10–400 mV）、输出模式 双模/HID/UDP、四套档案切换、固件版本、供电轨电压 |
| 日志 | 握手、超时、参数被拒等事件，保留最近 80 行 |
| RTT 统计（v0.1.1） | 每个 0xA8→0xA9 样本自动入表；连接卡显示 `n / min / P50 / P95 / max`，P95>200 变橙；「导出」写 `m32_rtt.csv`（优先 `/storage/emulated/0/Android/media/com.dwgc.mobile/`，失败退回应用私有目录），「清零」重新计数 |
| 刷新与功耗（v0.1.2） | 0xA5 入站 100 Hz 但通知 QML 合并到最多 25 Hz（40 ms 单次定时器），去掉摇杆圆点动画 → 界面跟手；Android 启动即 `FLAG_KEEP_SCREEN_ON` 常亮；0xA6 仅在 mode/rail 变化时通知 |
| 死区滑条（v0.1.2 / 修复 v0.1.4） | 可调范围标注「29–145 mV（2%–10%）」（v0.1.10 起滑条 `from/to` 与固件 v0.9.56 `DEADZONE_MIN_MV/MAX_MV` 同步，v0.1.9 及以前为 10–400 mV）；拖动时只改本地点值，「应用」仅在未应用且有连接时可点。**v0.1.4 修复回弹**：按住滑条或 `dzPending` 未应用时，5 s 全量回读不再覆盖滑条；点“应用”先清 pending 再写，切档案清 pending 并同步 |
| 配置备份/恢复（v0.1.7） | 把四套档案（各 92 B `ParamBlob`，含零点/量程/死区/曲线/模式）按槽读回并写成 `Android/media/com.dwgc.mobile/dwgc_backup.json`（`schema=dwgc.backup.v1`、`profiles.p1..p4` 为 184 位 hex 或 null、`activeProfile`）；恢复时逐槽写回 p1..p4 并自动切回备份时的档案号。走 `0xAB` 请求 / `0xAC` 应答 |
| 校准引导（v0.1.7） | 三步向导：①松手回中看五路 raw mV（250 ms 轮询 field 11..15）→ ②发送 field 10 val=1 清极值，按提示扫满左右摇杆和扳机 → ③回中后发送 val=2 一键校准（等价串口 `c`），也可选「仅重取中位」（val=3，等价 `z`）。设备拒绝（原始中位不合理）时给出提示并留在当前步骤 |
| 固件升级（v0.1.7） | 纯 AP 本地 HTTP OTA：列出 `Android/media/com.dwgc.mobile/*.bin`（可放多个，下拉框选定），选中后经 `QHttpMultiPart` POST 到 `http://192.168.4.1/api/ota?size=…&crc32=…`；上传过程显示进度，设备校验长度/CRC32 通过后才切分区重启；Android 清单显式 `usesCleartextTraffic=true` 允许本地 HTTP |
| 旧固件 OTA 防护（v0.1.8） | 本地 `/api/ota` 是固件 v0.9.50 才有的接口。当前板子固件 `< 950`（例如从 v0.9.50 降到 v0.9.49）时，升级卡显示橙色警告并禁用「开始升级」，C++ 侧也拦截并提示「请先用 USB 烧录 v0.9.50+」；避免误以为目录放两个包冲突 |
| 界面改版（v0.1.9） | 固定顶栏（D 徽标 + 标题 + 连接状态胶囊，红点呼吸 = 等待设备，点胶囊回「监控」页）＋底部四页签：**监控 / 调参 / 工具 / 日志**。监控页 = 连接卡（IP + 连接/断开 44 高、状态 + RTT 徽章、RTT 五格统计 `样本 N/MIN/P50/P95/MAX` + 清零/导出 58×32）＋「实时输入」主卡（双摇杆盘 168 px 同心圆/十字线/光晕、扳机双向条带 `-1000/0/+1000` 刻度、按键字节徽章）。调参页 = 设备参数卡（自定义深色滑条 + 未应用提示、输出模式 40 高分段按钮 + 模式差异说明 + 仅 HID 掉线警示、四套档案 2×2 卡片并标注出厂预设死区）。工具页 = 三组手风琴（校准引导 / 配置备份·恢复 / 固件升级），头部显示步骤或状态摘要，一次只展开一组；原有按钮、文案、禁用条件与 `link` 调用不变。日志页 = 整页等宽日志框（自动滚到底）+ 刷新参数。同时修正固件版本显示：`FW_VER_NUM 955` 原显示 `v9.55`，现按固件 `FW_VERSION` 口径显示 `v0.9.55` |
| 扳机双向条修复（v0.1.10） | 填充矩形宽度改为 `(trigBar.width / 2) * Math.min(1000, Math.abs(link.trig)) / 1000.0`：±500 填到半侧一半、±1000 正好填满整条一侧、超量程（如 ±1200）钳在端点不越出显示槽；数值文字始终按原值显示（v0.1.9 原式按整条宽 /1000，abs(trig)>500 即冲出显示槽）。同版并入 12-22 的固件 v0.9.56 口径同步：死区滑条 29–145 mV、UA 取 `applicationVersion()`（`main.cpp` 设 0.1.10） |

界面为竖屏四页签（v0.1.9 起；v0.1.8 及之前为单列滚动），窗口取 `min(400, Screen.width) × min(860, Screen.height)`；Android 上即手机屏宽，桌面调试时 400×860。桌面调试/截图可用命令行参数 `--tab=0..3`、`--tool=0..3`、`--ip=地址` 直接进入指定状态（Android 启动无这些参数，自动忽略）。

## 2. 目录

```
android/
├─ DWGC_Mobile/          Qt Quick 工程（CMake）
│  ├─ CMakeLists.txt
│  ├─ android/AndroidManifest.xml   自定义清单（v0.1.7：usesCleartextTraffic=true；v0.1.9：android:icon/roundIcon 指向 @mipmap/ic_launcher(/_round)）
│  ├─ android/res/       启动图标资源（mipmap-anydpi-v26 自适应 XML + 5 档密度 PNG，候选 D 双摇杆）
│  ├─ main.cpp
│  ├─ udpclient.h/.cpp   UDP 协议、配置备份/恢复、校准与 HTTP OTA 状态机
│  └─ Main.qml           界面
├─ build-desktop/        MinGW 桌面构建目录
├─ build-android/        arm64-v8a 构建目录
├─ build-android-x86_64/ x86_64 模拟器验证目录
├─ cover/                封面（v0.1.9 四张 JPEG + 改版说明《封面与UI改版说明_v019.md》）
├─ icon/                 应用启动图标候选 JPEG ×4 + 预览拼图 + 说明《图标说明.md》（v0.1.9）
├─ ui-design/            UI 设计归档（v0.1.9）：01-界面截图（10 张 JPEG）/ 02-应用启动图标 / 03-宣传封面 / 04-设计规范 + README.md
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

产物：`build-android/android-build/build/outputs/apk/release/android-build-release-unsigned.apk`（未签名）→ `zipalign -f -p 4` → `apksigner` 用 `android/dwgc-debug.keystore`（alias `dwgc`）签成 `dist/DWGC_Mobile_v0.1.10.apk`。版本记录：**v0.1.10：修扳机双向条溢出（宽度改按半宽 * min(abs(trig),1000) / 1000，±1000 满量程不再冲出显示槽）；同步固件 v0.9.56 死区口径（滑条 29–145 mV、`qBound(29,…,145)`）与 UA 取 `applicationVersion()`（0.1.10 / versionCode 11）；**v0.1.9：界面改版为底部四页签（监控/调参/工具/日志）+ 固定顶栏状态胶囊 + 手风琴工具页 + 自定义滑条/摇杆盘；修正固件版本显示 v0.9.55；新增桌面调试参数 `--tab/--tool/--ip`；**v0.1.8：旧固件（<950）禁用本地 OTA + 橙色提示需 USB 烧回，C++ 侧同样拦截；**v0.1.7：三项功能（配置备份/恢复 JSON、校准引导、纯 AP HTTP 固件升级）+ 首次连上立即补读参数 + `DWGC_LOCAL_PORT` 测试口；v0.1.6：状态翻转 `DWGC_STATE` 日志、看门狗阈值 1.2 s；v0.1.5：50 ms 独立看门狗、阈值 1.3 s；v0.1.4：死区滑条不被 5 s 回读拉回；v0.1.3：修「档案读回包→refresh」自激刷新循环；v0.1.2：界面 25 Hz 节流、死区滑条范围提示、切档案自动重读、常亮屏；v0.1.1：RTT 统计与 CSV 导出；v0.1.0 首版。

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

1. 给板子烧 **v0.9.51 纯 AP 版**（`firmware/releases/v0.9.51/纯AP版/DWGC_Joystick_v0951.bin`，`ONENET_ENABLE=0`；已在 12-20 烧到当前板子并清空 otadata 确保从 app0 启动）。v0.9.50 起带 field 10/11..15、`0xAB/0xAC` 和 `/api/ota`；v0.9.51 修复校准引导五路 raw mV 因环形缓冲已消费而只偶发一路非 0 的 bug。OneNET 版 v0.9.49 不能用于这三项 App 功能。
2. 手机 Wi-Fi 连 `DWGC-AP`（默认密码见 `docs/接线表.md`）。
3. 安装 `dist/DWGC_Mobile_v0.1.10.apk`，打开即自动连接。首包应答会立刻补读当前档案/死区/模式。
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

## 7. 封面（cover/，v0.1.9）

| 文件 | 尺寸 | 用途 |
|---|---|---|
| `cover/DWGC_App_Cover_Main_9x16.jpg` | 1080×1920 | 主封面 / 应用展示 / 答辩封面（手机内为 v0.1.9 新界面） |
| `cover/DWGC_App_Cover_PPT_16x9.jpg` | 1920×1080 | 汇报 PPT 封面 / 头图（左文右图，蓝色主调） |
| `cover/DWGC_App_Cover_Square_1x1.jpg` | 1080×1080 | 展板角标 / 头像 / 商店方图（D 徽标 + 左右摇杆同心圆） |
| `cover/DWGC_App_Cover_Func_9x16.jpg` | 1080×1920 | 功能海报（实时输入 / 死区调节 / 四套档案 / 校准引导 / 配置备份 / 固件升级） |

早期 `cover/DWGC_App_Cover_9x16.jpg` 为 v0.1.7 旧版封面，留档不再作为主封面；改版依据与验证记录见 `cover/封面与UI改版说明_v019.md`。

- **12-21 v0.1.9 验证**：桌面构建 `appDWGC_Mobile.exe` 启动无 QML 报错；`--tab/--tool` 逐页截图核对（监控、调参、工具三态、日志）；鼠标点击实测底部页签切换与手风琴展开/收起；`DWGC_LOCAL_PORT=4211` + 本机模拟设备（`_audit/test_app_v019/sim2.py`，回 0xA9 + 推 0xA5/0xA6）实测绿灯常亮、轴值/扳机/按键/RTT 五格统计/档案 2 高亮/固件版本 `v0.9.55` 显示正确；APK 构建 `BUILD SUCCESSFUL`，zipalign + apksigner 签名通过 `verify`（versionCode 10 / versionName 0.1.9，证书指纹同 v0.1.8）。
- **12-22 v0.1.10 验证（扳机条修复 + 死区口径同步）**：桌面构建通过；`DWGC_LOCAL_PORT=4211` + 本机模拟设备 `_audit/test_app_v0110/sim_trig.py`（trig 由 `trig_value.txt` 指定）+ `_t/app_v0110_trig_test.ps1` 逐值截图 `_t/app_v0110_trig/trig_{0,250,500,750,1000,-500,-1000,1200,-1200}.png`，拼图 `_t/app_v0110_trig/sheet_trig.png` 核对：±500 恰好填到半侧一半、±1000 填满整条一侧并贴合显示槽圆角端、±1200 钳在端点不越界，数值文字按原值显示（1000/±1000/±1200），`DWGC_STATE GREEN`、无 QML 报错；arm64 APK `BUILD SUCCESSFUL` + zipalign + apksigner `verify` 通过：`dist/DWGC_Mobile_v0.1.10.apk` 56,432,030 B，versionCode 11 / versionName 0.1.10，SHA256 `BD28A20FCED418E41630E7A2DFAF9D937DC807130568B1876BCCD3017F5C1788`（`_audit/app_v0110/{cfg,build,align,sign,verify}.log`、`badging.txt`、`status.txt`），包内 `libappDWGC_Mobile_arm64-v8a.so` 含 QML 串 `0.1.10` 与 `trigMag`。**未真机安装**（12-22 本机 adb 无设备），待装包复核。

## 8. 应用启动图标（icon/ + android/res，v0.1.9）

桌面「安装后看到的图标」。此前 Qt 模板未配图标（APK 清单无 `android:icon`，系统显示默认机器人）；v0.1.9 已补齐并同版重打包。

| 文件 | 内容 |
|---|---|
| `icon/DWGC_AppIcon_D_DualStick.jpg` | **已采用**（12-21 用户选定）：左绿右蓝两个俯视摇杆盘 + 无线波纹，1024×1024 JPEG |
| `icon/DWGC_AppIcon_A_NeonD.jpg` | 备选 A：霓虹 D 徽标（与顶栏 D 徽标、主封面同一符号） |
| `icon/DWGC_AppIcon_B_GradientStick.jpg` | 候选 B：绿→蓝渐变底 + 白色俯视摇杆与信号弧 |
| `icon/DWGC_AppIcon_C_GamepadD.jpg` | 候选 C：手柄剪影 + D 字 |
| `icon/DWGC_AppIcon_Previews.jpg` | 预览拼图：圆角方形遮罩 / 圆形遮罩 / 64 px、44 px 桌面缩略 |
| `icon/图标说明.md` | 候选说明、资源规格、校验与换图标方法 |
| `DWGC_Mobile/android/res/` | 候选 D 的 Android 图标资源：`mipmap-anydpi-v26/ic_launcher(.round).xml` 自适应图标 + 5 档密度 `ic_launcher.png`（48–192，圆角方形满版）/ `ic_launcher_round.png`（圆形满版）/ `ic_launcher_foreground.png`（108 dp，原图缩 74% 居中，双摇杆主体宽约 59% 画布，在 66 dp 安全区内）+ `values/ic_launcher_background.xml`（`#0E1424`） |
| `DWGC_Mobile/android/AndroidManifest.xml` | `<application>` 增加 `android:icon="@mipmap/ic_launcher"`、`android:roundIcon="@mipmap/ic_launcher_round"` |

- **12-21 图标校验**：真实前景 PNG 按自适应规则（中心 72/108 可见区）套圆角方形/圆形遮罩模拟，双摇杆盘与无线弧完整无裁切（`_t/icon_adaptive_check.jpg`）；同版重打包 `BUILD SUCCESSFUL`，zipalign + 签名 `verify` 通过（versionCode 10 / 0.1.9，56,432,030 B，SHA256 `38B41C6409F513AD72E6811D5F56CA50F3576AC06373DFCB51999137C461B37E`）；`aapt2 dump badging` 的 `application-icon-160…640` 指向 `res/BW.xml`（AGP 资源路径压缩后的 `mipmap-anydpi-v26/ic_launcher.xml`，xmltree 为 `<adaptive-icon>`）；`aapt2 dump resources` 可见 `color/ic_launcher_background`=`#ff0e1424`、`mipmap/ic_launcher`（5 档 PNG + anydpi XML）、`mipmap/ic_launcher_round`、`mipmap/ic_launcher_foreground` 五档均已打包，提取 `res/as.png`（432×432，画面为候选 D）、`res/o-.png`（192×192）核对无误（AGP 发布构建会重压 PNG，字节与源文件不同属正常）。**未上真机目视**；此前用候选 A 打过一版（56,374,686 B，SHA256 `FD1EEA1C…D294F0`），已被本版取代。