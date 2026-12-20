# -*- coding: utf-8 -*-
from pathlib import Path
import sys

def edit(path, pairs):
    p = Path(path); s = p.read_text(encoding='utf-8')
    for old, new in pairs:
        if old not in s:
            print('MISSING in', path, ':', old[:80].replace('\n', '\\n')); sys.exit(1)
        s = s.replace(old, new, 1)
    p.write_text(s, encoding='utf-8', newline='\n'); print('OK', path)

# ---------------- android/README.md ----------------
edit(r'D:\DWGC\android\README.md', [
('| 固件升级（v0.1.7） | 纯 AP 本地 HTTP OTA：列出 `Android/media/com.dwgc.mobile/*.bin`，选中后经 `QHttpMultiPart` POST 到 `http://192.168.4.1/api/ota?size=…&crc32=…`；上传过程显示进度，设备校验长度/CRC32 通过后才切分区重启；Android 清单显式 `usesCleartextTraffic=true` 允许本地 HTTP |',
 '| 固件升级（v0.1.7） | 纯 AP 本地 HTTP OTA：列出 `Android/media/com.dwgc.mobile/*.bin`（可放多个，下拉框选定），选中后经 `QHttpMultiPart` POST 到 `http://192.168.4.1/api/ota?size=…&crc32=…`；上传过程显示进度，设备校验长度/CRC32 通过后才切分区重启；Android 清单显式 `usesCleartextTraffic=true` 允许本地 HTTP |\n| 旧固件 OTA 防护（v0.1.8） | 本地 `/api/ota` 是固件 v0.9.50 才有的接口。当前板子固件 `< 950`（例如从 v0.9.50 降到 v0.9.49）时，升级卡显示橙色警告并禁用「开始升级」，C++ 侧也拦截并提示「请先用 USB 烧录 v0.9.50+」；避免误以为目录放两个包冲突 |'),
('产物：`build-android/android-build/build/outputs/apk/release/android-build-release-unsigned.apk`（未签名）→ `zipalign -f -p 4` → `apksigner` 用 `android/dwgc-debug.keystore`（alias `dwgc`）签成 `dist/DWGC_Mobile_v0.1.7.apk`。版本记录：**v0.1.7：三项功能（配置备份/恢复 JSON、校准引导、纯 AP HTTP 固件升级）+ 首次连上立即补读参数 + `DWGC_LOCAL_PORT` 测试口**；',
 '产物：`build-android/android-build/build/outputs/apk/release/android-build-release-unsigned.apk`（未签名）→ `zipalign -f -p 4` → `apksigner` 用 `android/dwgc-debug.keystore`（alias `dwgc`）签成 `dist/DWGC_Mobile_v0.1.8.apk`。版本记录：**v0.1.8：旧固件（<950）禁用本地 OTA + 橙色提示需 USB 烧回，C++ 侧同样拦截；**v0.1.7：三项功能（配置备份/恢复 JSON、校准引导、纯 AP HTTP 固件升级）+ 首次连上立即补读参数 + `DWGC_LOCAL_PORT` 测试口；'),
('固件版本（v0.9.50 为 `950`，v0.9.48 为 `948`）', '固件版本（v0.9.51 为 `951`，v0.9.50 为 `950`，v0.9.48 为 `948`）'),
('1. 给板子烧 **v0.9.50 纯 AP 版**（`firmware/_build_v0946/DWGC_Joystick_v0950.bin`，`ONENET_ENABLE=0`；已在 12-18 烧到当前板子）。v0.9.50 才带 field 10/11..15、`0xAB/0xAC` 和 `/api/ota`；OneNET 版 v0.9.49 不能用于这三项 App 功能。',
 '1. 给板子烧 **v0.9.51 纯 AP 版**（`firmware/_build_v0946/DWGC_Joystick_v0951.bin`，`ONENET_ENABLE=0`；已在 12-20 烧到当前板子并清空 otadata 确保从 app0 启动）。v0.9.50 起带 field 10/11..15、`0xAB/0xAC` 和 `/api/ota`；v0.9.51 修复校准引导五路 raw mV 因环形缓冲已消费而只偶发一路非 0 的 bug。OneNET 版 v0.9.49 不能用于这三项 App 功能。'),
('3. 安装 `dist/DWGC_Mobile_v0.1.7.apk`，打开即自动连接。首包应答会立刻补读当前档案/死区/模式。',
 '3. 安装 `dist/DWGC_Mobile_v0.1.8.apk`，打开即自动连接。首包应答会立刻补读当前档案/死区/模式。'),
('9. 固件升级：先把 `.bin` 放到 `Android/media/com.dwgc.mobile/`（例如 `DWGC_Joystick_v0950.bin`），点「刷新列表」选中，点两次「开始升级」确认。升级中设备停止遥测、App 会短暂红点，重启后约数秒自动回绿，顶部版本号应变为新版本。**只支持纯 AP 版 v0.9.50 及以上**；OneNET 固件仍用云端属性 OTA。',
 '9. 固件升级：先把 `.bin` 放到 `Android/media/com.dwgc.mobile/`，目录允许放**多个** `.bin`，点「刷新列表」后用下拉框选中要传的那个，再点两次「开始升级」确认。升级中设备停止遥测、App 会短暂红点，重启后约数秒自动回绿，顶部版本号应变为新版本。**只支持纯 AP 版 v0.9.50 及以上**；如果板子已经降到 v0.9.49（该版本没有 `/api/ota` 服务），App 会禁用升级并提示，必须用 USB（CH343 COM14 或原生口下载模式）烧回 v0.9.50+——**通过 App OTA 降到低版本后不能再用 App 升回来**。OneNET 固件仍用云端属性 OTA。'),
('- 固件升级的 `.bin` 通过应用私有媒体目录 `Android/media/com.dwgc.mobile/` 选取（系统文件选择器 + SAF `content://` 在当前 Qt 工程未接 JNI，故意不做）；电脑端调试可用环境变量 `DWGC_FW_DIR` 指向任意固件目录。HTTP OTA 仅纯 AP 版 v0.9.50 起支持；OneNET 版用平台属性 OTA。',
 '- 固件升级的 `.bin` 通过应用私有媒体目录 `Android/media/com.dwgc.mobile/` 选取（系统文件选择器 + SAF `content://` 在当前 Qt 工程未接 JNI，故意不做）；目录可放多个 `.bin` 由下拉框选择。电脑端调试可用环境变量 `DWGC_FW_DIR` 指向任意固件目录。HTTP OTA 仅纯 AP 版 v0.9.50 起支持；OneNET 版用平台属性 OTA。**降级到 v0.9.49 后本地 OTA 服务消失，App 无法升回，需 USB 重烧**（实测 12-20；App v0.1.8 已加禁用与提示）。'),
('- 配置备份 JSON 里的 92 B blob 由固件在恢复时复核 magic/version/CRC16/合理性；App 只检查长度 184 hex→92 B 与 schema。旧固件（<v0.9.50）不支持 `0xAB/0xAC`、field 10/11..15，会表现为备份/恢复超时或校准无响应，请先烧 v0.9.50。',
 '- 配置备份 JSON 里的 92 B blob 由固件在恢复时复核 magic/version/CRC16/合理性；App 只检查长度 184 hex→92 B 与 schema。旧固件（<v0.9.50）不支持 `0xAB/0xAC`、field 10/11..15，会表现为备份/恢复超时或校准无响应，请先烧 v0.9.51。\n- **12-20 真机测试记录**：配置备份/恢复通过；本地 OTA 从 v0.9.50 升到 v0.9.50（同版）成功、降到 v0.9.49 成功，但从 v0.9.49 经 App 升回失败——原因不是目录放两个 `.bin`，而是 v0.9.49 没有 `/api/ota` 服务；校准引导 raw mV 只有 LY=1650 其他为 0，根因是固件用 `g_wr != g_rd` 判“有无样本”，主循环发送遥测会把 `g_rd` 追平导致多数请求读空环；v0.9.51 改为 `copyLatestSample()`（只要 `g_wr != 0` 就取最近写入的一帧），实机复测待做。'),
])

# ---------------- 项目状态.md ----------------
p = Path(r'D:\DWGC\docs\项目状态.md'); s = p.read_text(encoding='utf-8')
needle = '> 最后更新：2026-12-18 上午（当前板上固件'
assert needle in s
newblock = '''> 最后更新：2026-12-20 傍晚（当前板上固件 **v0.9.51 纯 AP / `ONENET_ENABLE=0`** 已通过 CH343 `COM14` 烧录：`firmware/_build_v0946/DWGC_Joystick_v0951.bin`，1,081,136 B，CRC32 `1018251075`，SHA256 `C5B1CC3FBC38E6C1E7BFE6A48D1F278B00BB09A2B753DEC7B2EECC...`；烧后清空 `otadata` 确保从 app0 启动，`_t/flash_v0951.log` + `_t/flash_v0951_otadata.log`。手机端 APK **v0.1.8**：`android/dist/DWGC_Mobile_v0.1.8.apk`，55,726,566 B，SHA256 `2D9194229433867281EFA56C01C5E09C729822777541BC42CCB26FAF9846C379`）。
>
> **12-20 手机真机测试与两处问题收口**：① **配置备份/恢复真机通过**（用户确认正确）。② **OTA 降级陷阱**：真机从 v0.9.50 升级成功、降到 v0.9.49 也成功，但从 v0.9.49 想用 App 升回 v0.9.50 失败；根因不是目录放两个 `.bin`（App 支持多个 bin 下拉选择），而是 `/api/ota` 从 v0.9.50 才有，v0.9.49 无此服务。处置：v0.1.8 在 `fwVer < 950` 时禁用「开始升级」并橙色提示需 USB 烧回，C++ 侧 `startFirmwareUpgrade` 同样拦截；板上已用 CH343 COM14 直接烧 v0.9.51 并清 otadata（旧自升级槽指针一并复位）。③ **校准引导 raw mV 只有 LY=1650**：真机现场 5 路里只一路非 0，根因是 v0.9.50 里 field 11..15 / 串口 `v` / `runCalibFromLatest()` 用 `g_wr != g_rd` 判有无样本——主循环每 20 ms 发送遥测时把 `g_rd` 追到 `g_wr`，UDP 参数/校准请求多数落在空环窗口返回 0；v0.9.51 新增 `copyLatestSample()`：`g_wr != 0` 即拷最近写入的一帧，三处统一改用它。**固件已烧板 Hash verified，待用户用新 APK v0.1.8 在真机复测五路 raw 与校准（以及一次 OTA 自升级）**。④ 旧 M32/M33 实测口径不变；任务书功能条款缺口仍只剩设计报告页数，M14 未达结论不变。
>
> **12-18 历史快照**（当时板上固件'''
s = s.replace(needle, newblock, 1)
p.write_text(s, encoding='utf-8', newline='\n'); print('OK project status')

# ---------------- 验收规格台账.md ----------------
edit(r'D:\DWGC\docs\验收规格台账.md', [
('# DWGC 验收规格台账（SPEC v1，2026-12-18；App 三项闭合 v0.9.50 + APK v0.1.7，总账 31 项不变）',
 '# DWGC 验收规格台账（SPEC v1，2026-12-20；App 三项真机部分验收 v0.9.51 + APK v0.1.8，总账 31 项不变）'),
('**任务书功能条款（非指标行）缺口**：① 手机端三项（校准引导/固件升级/配置备份恢复）**已于 12-18 在固件 v0.9.50 + APK v0.1.7 实现并通过 PC 模拟设备/桌面端联调**（见 §0.2；手机真机目视待装 APK 补测）；',
 '**任务书功能条款（非指标行）缺口**：① 手机端三项（校准引导/固件升级/配置备份恢复）**已实现；12-20 真机实测配置备份/恢复通过，OTA 本地升级/降级路径已验证但发现 v0.9.49 无 `/api/ota` 的降级陷阱，校准引导 raw 读空环 bug 已在 v0.9.51 修复并烧板、待真机复测**（见 §0.2、§0.3）；'),
('- **未做/边界**：手机真机安装与目视验收（ADB 无设备，需用户手动装包）；纯 AP HTTP OTA 仅 v0.9.50 纯 AP 固件支持，OneNET 版继续用平台属性 OTA；v0.9.50 未重编 OneNET 版（不改动已验证的 M33/云端 OTA 基线）。旧 M32/M33 实测结论仍基于各自当时固件与 App v0.1.6，达标判定不变。\n\n\n## 1 逐项台账',
 '''- **未做/边界**：手机真机安装与目视验收（ADB 无设备，需用户手动装包）；纯 AP HTTP OTA 仅 v0.9.50 纯 AP 固件支持，OneNET 版继续用平台属性 OTA；v0.9.50 未重编 OneNET 版（不改动已验证的 M33/云端 OTA 基线）。旧 M32/M33 实测结论仍基于各自当时固件与 App v0.1.6，达标判定不变。

### 0.3 手机真机实测与 v0.9.51 / APK v0.1.8 修复（2026-12-20）
- **真机已通过**：配置备份/恢复到本地 JSON 正确（用户 12-20 确认）。本地 OTA 上传/重启到 v0.9.50 成功，从 v0.9.50 降到 v0.9.49 成功。
- **真机暴露问题 1（降级后无法用 App 升回）**：从 v0.9.49 试图经 App 升回 v0.9.50 失败。根因不是目录放两个 `.bin`（App 会列出多个 `.bin` 下拉选择），而是 **`/api/ota` 从 v0.9.50 才编译**，v0.9.49 板子上没有 HTTP OTA 服务；降到 v0.9.49 后设备只能通过 USB 重烧回 v0.9.50+。**处置**：App v0.1.8 在 `fwVer<950` 时禁用升级按钮并橙色提示需 USB 烧回，C++ 层也拦截；当前板子已通过 CH343 `COM14` `esptool write-flash 0x10000` 烧 v0.9.51（`Hash of data verified`，`_t/flash_v0951.log`），并 `erase-region 0xE000 0x2000` 清空 otadata 后硬复位（`_t/flash_v0951_otadata.log`），避免 OTA 降级后仍指向旧 app1 槽。
- **真机暴露问题 2（校准引导 raw 只有 LY=1650，其余 0）**：v0.9.50 在 field 11..15、串口 `v`、`runCalibFromLatest()` 里用 `g_wr != g_rd` 判环形缓冲有无样本；主循环每 20 ms 发送遥测时把 `g_rd` 追到 `g_wr`，手机请求多数落在空环窗口→返回 0，偶发一帧刚写入才有一路 1650。**v0.9.51 修复**：新增 `copyLatestSample()`，只看 `g_wr != 0` 并拷贝最近写入的一帧，三处统一改用；编译 Flash 1,080,889 B / 82%、RAM 95,972 B / 29%，bin 1,081,136 B / CRC32 1018251075 / SHA256 `C5B1CC3F…74D23`，已通过 COM14 烧板 `Hash of data verified`。**待真机复测五路 raw 与校准命令**（旧 v0.9.50 可能同时存在 `runCalibFromLatest` 误报 no sample 风险，v0.9.51 一并修）。
- **当前 APK**：`android/dist/DWGC_Mobile_v0.1.8.apk`（versionName 0.1.8 / versionCode 9，55,726,566 B，SHA256 `2D9194229433867281EFA56C01C5E09C729822777541BC42CCB26FAF9846C379`，debug 证书，ARM64，`usesCleartextTraffic=true` 已核对）；桌面/Android 构建通过，offscreen 启动无 QML 报错。真机复测前不改写“手机真机全部通过”的结论。

## 1 逐项台账'''),
])

# ---------------- 代码变更记录.md ----------------
edit(r'D:\DWGC\docs\代码变更记录.md', [
('**项目**：无线体感游戏摇杆系统　**最后更新**：2026-12-18 上午（固件 **v0.9.50 纯 AP 已烧板 / ch11 / ONENET_ENABLE=0**；手机端 APK v0.1.7；OneNET v0.9.49 仅归档）',
 '**项目**：无线体感游戏摇杆系统　**最后更新**：2026-12-20 傍晚（固件 **v0.9.51 纯 AP 已烧板 / ch11 / ONENET_ENABLE=0**；手机端 APK v0.1.8；OneNET v0.9.49 仅归档）'),
('- 构建/签名/使用细节见 `android/README.md`；当前产物 `android/dist/DWGC_Mobile_v0.1.7.apk`（arm64-v8a，debug 证书，versionName 0.1.7 / versionCode 8，55,726,566 B，SHA256 `61C9D7BAC9DF35971BE7B32FA58F380FC812963ADA2DFE6BA4278DEA7429521A`）；历史包 v0.1.0—v0.1.6 保留在同目录。v0.1.7 新增 `android/AndroidManifest.xml`（`usesCleartextTraffic=true`，允许访问本地 `http://192.168.4.1/api/ota`），`CMakeLists.txt` 升 0.1.7/code 8 并设置 `QT_ANDROID_PACKAGE_SOURCE_DIR`。',
 '- 构建/签名/使用细节见 `android/README.md`；当前产物 `android/dist/DWGC_Mobile_v0.1.8.apk`（arm64-v8a，debug 证书，versionName 0.1.8 / versionCode 9，55,726,566 B，SHA256 `2D9194229433867281EFA56C01C5E09C729822777541BC42CCB26FAF9846C379`）；历史包 v0.1.0—v0.1.7 保留在同目录。v0.1.8：`Main.qml` 新增 `otaVersionOk: link.fwVer >= 950`，固件低于 950 时禁用升级按钮并显示橙色提示；`udpclient.cpp` `startFirmwareUpgrade()` 对 `m_fwVer < 950` 直接拒绝并说明需 USB 烧回；UA 升 `DWGC_Mobile/0.1.8`。v0.1.7 新增 `android/AndroidManifest.xml`（`usesCleartextTraffic=true`），`CMakeLists.txt` 升 0.1.7/code 8 并设置 `QT_ANDROID_PACKAGE_SOURCE_DIR`。'),
('> 倒序排列，最新的在最前。每条格式固定：平台 → 文件位置 → 改前 → 改后 → 原因 → 影响 → 验证。\n\n',
'''> 倒序排列，最新的在最前。每条格式固定：平台 → 文件位置 → 改前 → 改后 → 原因 → 影响 → 验证。

### 2026-12-20 傍晚　固件 **v0.9.51**：修复校准引导 raw mV 读空环；App **v0.1.8**：旧固件禁用本地 OTA

- **平台**：ESP32-S3 固件（`firmware/DWGC_Joystick/DWGC_Joystick.ino`、`config.h`）+ Qt for Android App（`android/DWGC_Mobile/{CMakeLists.txt,udpclient.cpp,Main.qml}`）。
- **改前（固件 v0.9.50）**：真机校准引导五路 raw mV 只偶发一路（LY=1650）非 0；`field=11..15` 读环条件为 `wr != g_rd && (wr-g_rd)<=RING_CAP`，`runCalibFromLatest()` 与串口 `v` 同样用 `wr != g_rd` 判样本。主循环发送遥测时把 `g_rd` 推平到 `g_wr`，手机 UDP 请求多数落在空环窗口→返回 0；只有恰逢下一次采样写入才短暂非空。
- **改后（固件 v0.9.51）**：`config.h` 升 `FW_VERSION "v0.9.51"` / `FW_VER_NUM 951`；新增 `static bool copyLatestSample(SampleRec *out)`：只要 `g_wr != 0` 就 `__sync_synchronize()` 后拷贝 `g_ring[(g_wr-1)&(RING_CAP-1)]`，不再依赖 `g_rd`；field 11..15、`runCalibFromLatest()`、串口 `v` 三处统一改用它；OLED 版本串与启动横幅升 v0.9.51。
- **改前（App v0.1.7）**：OTA 升级按钮只看 `connected` 与文件列表；若板子被降到 v0.9.49（无 `/api/ota` 服务），点击升级仍会发出 POST 并报模糊失败。目录支持多个 `.bin`（QDir 列 `*.bin`，QML ComboBox 选择），并非失败根因。
- **改后（App v0.1.8）**：`CMakeLists` 0.1.8 / versionCode 9；`Main.qml` 加 `readonly property bool otaVersionOk: link.fwVer >= 950`，低于 950 时升级按钮禁用、显示橙色说明「请先用 USB 烧录 v0.9.50 或更高版本」；`udpclient.cpp::startFirmwareUpgrade()` 同步拦截 `m_fwVer < 950` 并写状态/日志；说明文字补充降级后无法经 App 升回的边界。
- **原因**：12-20 手机真机测试暴露的两处实际问题；备份/恢复真机确认正确，OTA 降级后失败不是目录双包冲突而是低版本无服务端，raw 只一路非 0 是环形缓冲空环误判。
- **影响**：`field 11..15`、串口 `v` 与手机校准不再受主循环发送相位影响；App 对 v0.9.49 及以下明确阻断本地 OTA。板子已烧 v0.9.51 并清 otadata（`erase-region 0xE000 0x2000`）确保从 app0 启动；NVS/四套档案不动。
- **验证**：固件 arduino-cli 编译通过（`_audit/build_v0951_ap.log`：Sketch 1,080,889 B / 82%，RAM 95,972 B / 29%；bin `firmware/_build_v0946/DWGC_Joystick_v0951.bin` 1,081,136 B，首字节 0xE9，CRC32 `1018251075`，SHA256 `C5B1CC3FBC38E6C1E7BFE6A48D1F278B00BB09A2B753DEC7B2EECCCD17474D23`）；CH343 `COM14` `esptool --chip esp32s3 -p COM14 -b 921600 write-flash 0x10000` 成功 `Hash of data verified`（`_t/flash_v0951.log`），随后 `--after hard-reset erase-region 0xE000 0x2000` 清除降级遗留的 otadata 槽指针（`_t/flash_v0951_otadata.log`）。App Android 构建 `BUILD SUCCESSFUL`（`_audit/app_v018_build.log`），zipalign/apksigner 签名并通过 verify，产物 `android/dist/DWGC_Mobile_v0.1.8.apk`（55,726,566 B，SHA256 `2D9194229433867281EFA56C01C5E09C729822777541BC42CCB26FAF9846C379`，versionCode 9 / versionName 0.1.8，清单 `usesCleartextTraffic=true` 已核对）；桌面版编译通过，offscreen 启动无 QML 报错（`_audit/app_v018_run.err` 仅字体目录提示）。**真机复测五路 raw/校准及 v0.1.8 升级待用户操作**。

'''),
])

# ---------------- 串口指令手册.md ----------------
edit(r'D:\DWGC\docs\串口指令手册.md', [
('# DWGC 串口指令手册（固件 v0.9.50 纯 AP）',
 '# DWGC 串口指令手册（固件 v0.9.51 纯 AP）'),
('12-18 v0.9.50（纯 AP）**：`c`/`z` 成功后落盘顺序修正（先零点快照再 `saveParams`，已归档时同步 `profileSave` 当前槽）；手机 `0xA8` field 10 与串口共用同一校准实现，并新增 0xAB/0xAC 档案整包读写与本地 `POST /api/ota`（非串口指令，见 `docs/测试手册.md` T12）。',
 '12-18 v0.9.50（纯 AP）**：`c`/`z` 成功后落盘顺序修正（先零点快照再 `saveParams`，已归档时同步 `profileSave` 当前槽）；手机 `0xA8` field 10 与串口共用同一校准实现，并新增 0xAB/0xAC 档案整包读写与本地 `POST /api/ota`（非串口指令，见 `docs/测试手册.md` T12）。**12-20 v0.9.51**：修复 `v` / field 11..15 / `c`·`z` 用 `wr != g_rd` 判样本导致空环读出 0 或误报 no sample；改为 `copyLatestSample()` 总是取最近写入帧。'),
])

# ---------------- 测试手册.md ----------------
edit(r'D:\DWGC\docs\测试手册.md', [
('### T12　App v0.1.7 三项功能（配置备份/恢复、校准引导、本地 HTTP OTA）　← 12-18 代码与 PC 模拟联调通过，手机真机待走查',
 '### T12　App v0.1.7/v0.1.8 三项功能（配置备份/恢复、校准引导、本地 HTTP OTA）　← 12-18 PC 模拟通过；12-20 真机：备份恢复通过，校准 raw 已修 v0.9.51 待复测'),
('板子已烧 **v0.9.50 纯 AP**（`firmware/_build_v0946/DWGC_Joystick_v0950.bin`），串口横幅版本为 v0.9.50；手机装 `android/dist/DWGC_Mobile_v0.1.7.apk` 并连 `DWGC-AP`。手机与电脑不要同时抢 192.168.4.2。',
 '板子已烧 **v0.9.51 纯 AP**（`firmware/_build_v0946/DWGC_Joystick_v0951.bin`），串口横幅版本为 v0.9.51；手机装 `android/dist/DWGC_Mobile_v0.1.8.apk` 并连 `DWGC-AP`。手机与电脑不要同时抢 192.168.4.2。'),
('| 产出 | 手机截图：备份前后参数页、恢复后页、校准三步、升级前后版本号；`logcat` 中 `DWGC_STATE` 与 App 日志；必要时串口 `P`/`v` 截图。 |',
 '| 产出 | 手机截图：备份前后参数页、恢复后页、校准三步、升级前后版本号；`logcat` 中 `DWGC_STATE` 与 App 日志；必要时串口 `P`/`v` 截图。 |\n| 12-20 真机实测记录（APK v0.1.7 + 固件 v0.9.50→v0.9.49） | ① **配置备份/恢复通过**（用户确认正确）。② **本地 OTA**：升级到 v0.9.50 成功；再降到 v0.9.49 成功；从 v0.9.49 想升回 v0.9.50 **失败**——根因不是目录不能放两个 bin（App 支持多个 `.bin` 下拉选择），而是 `/api/ota` 从 v0.9.50 才有，v0.9.49 没有此服务端；只能 USB 重烧回 v0.9.50+。App v0.1.8 已对 `fwVer<950` 禁用升级并橙色提示。③ **校准引导 raw mV**：五路中只有 LY=1650 其他为 0；根因是 v0.9.50 用 `g_wr != g_rd` 判样本，主循环发送遥测已把 `g_rd` 追平，多数请求读空环返回 0；v0.9.51 改用 `copyLatestSample()`（`g_wr != 0` 即取最近写入帧），已通过 COM14 烧板 `Hash of data verified` 并清 otadata。**待用新 APK v0.1.8 在真机复测校准五路 raw、校准命令及一次 OTA（v0.9.51 自升级或相邻版本）**。 |'),
('| 边界/注意 | HTTP OTA 只在纯 AP v0.9.50 生效（`ONENET_ENABLE=0`）；OneNET 版用平台属性 OTA，v0.9.50 未编 OneNET 版。APK v0.1.7 用调试证书签名。升级前保持板子供电与 Wi-Fi 稳定，上传失败旧分区继续运行（串口仍是原版本）。 |',
 '| 边界/注意 | HTTP OTA 只在纯 AP v0.9.50 及以上生效（`ONENET_ENABLE=0`）；OneNET 版用平台属性 OTA，v0.9.50/v0.9.51 未编 OneNET 版。**不要用 App 把板子降到 v0.9.49 或更低后再指望 App 升回**——低版本无 `/api/ota`，需 USB（CH343 COM14 或原生下载口）重烧；若 OTA 降级后曾切换启动槽，USB 重烧 app0 后还需 `esptool --chip esp32s3 -p COM14 erase-region 0xE000 0x2000` 清 otadata 再复位（12-20 已为 v0.9.51 执行）。APK v0.1.8 用调试证书签名。升级前保持板子供电与 Wi-Fi 稳定，上传失败旧分区继续运行。 |'),
])