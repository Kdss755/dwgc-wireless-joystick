# -*- coding: utf-8 -*-
from pathlib import Path
import sys

def edit(path, pairs):
    p = Path(path); s = p.read_text(encoding='utf-8')
    for old, new in pairs:
        if old not in s:
            print('MISSING in', path, ':', old[:70].replace('\n','\\n')); sys.exit(1)
        s = s.replace(old, new, 1)
    p.write_text(s, encoding='utf-8', newline='\n'); print('OK', path)

# status small fixes
p = Path(r'D:\DWGC\docs\项目状态.md'); s = p.read_text(encoding='utf-8')
s = s.replace('RAM 95,872→95,972 B / 29%', 'RAM 95,972 B / 29%')
s = s.replace('旧 M32/M33 实测结论仍对应 v0.9.48/v0.1.6，不因本次新增功能改判', '旧 M32/M33 实测结论仍基于各自当时固件与 App v0.1.6，不因本次新增功能改判')
p.write_text(s, encoding='utf-8', newline='\n')

# ledger
edit(r'D:\DWGC\docs\验收规格台账.md', [
('# DWGC 验收规格台账（SPEC v1，2026-12-17 深夜；按任务书底线复核，v0.9.49 已上板）',
 '# DWGC 验收规格台账（SPEC v1，2026-12-18；App 三项闭合 v0.9.50 + APK v0.1.7，总账 31 项不变）'),
('**任务书功能条款缺口**：① 手机端三项（校准引导、固件升级、配置备份恢复）**待办（下一批）**；② 滤波组合、③ 默认死区 5% 已于 12-17 深夜 v0.9.49 闭合；④ 设计报告正文 ≥50 页尚未写（用户明确暂缓）。',
'''**任务书功能条款（非指标行）缺口**：① 手机端三项（校准引导/固件升级/配置备份恢复）**已于 12-18 在固件 v0.9.50 + APK v0.1.7 实现并通过 PC 模拟设备/桌面端联调**（见 §0.2；手机真机目视待装 APK 补测）；② 滤波组合、③ 默认死区 5% 已于 12-17 深夜 v0.9.49 闭合；④ 设计报告正文 ≥50 页尚未写（用户明确暂缓）。

### 0.2 v0.9.50 + APK v0.1.7 App 三项闭合（2026-12-18）
- **固件**：`firmware/_build_v0946/DWGC_Joystick_v0950.bin`（纯 AP，`ONENET_ENABLE=0`，1,081,184 B，CRC32 `3516729251`，SHA256 `D3E9F000…CDD1A1`），编译占用 Flash 1,080,937 B / 82%、RAM 95,972 B / 29%；COM15 `esptool write-flash 0x10000` 烧录 `Hash of data verified`（`_t/flash_v0950.log`）。当前板子已从 OneNET v0.9.49 切回纯 AP v0.9.50；OneNET v0.9.49 联网 bin 保留用于 M33/云端 OTA 复现。新接口：`0xAB/0xAC` 整包四套档案、`0xA8` field 10 校准 / field 11..15 raw mV、`POST /api/ota` + `GET /api/ota/status`（仅 `ONENET_ENABLE=0` 编译）。
- **App**：`android/dist/DWGC_Mobile_v0.1.7.apk`（arm64-v8a，debug 证书，versionName 0.1.7 / versionCode 8，55,726,566 B，SHA256 `61C9D7BAC9DF35971BE7B32FA58F380FC812963ADA2DFE6BA4278DEA7429521A`），新增「配置备份/恢复」「校准引导」「固件升级」三张卡；Android 清单 `android/AndroidManifest.xml` 加 `usesCleartextTraffic=true`。
- **已做验证**：`_audit/test_app_v017/test.log`（PC 模拟设备：UDP 4210 模拟 0xA8/A9、0xAB/AC；HTTP :80 接收 `/api/ota` multipart 并核对 size/CRC32）— 备份 3/4 套（p4 空槽 null）→ 恢复 p1..p3 逐字节 `match_export=True` 并切回档案 2；五路 raw mV 1650/1660/1670/1640/1700；校准 val=1/2 `result=0`；OTA 上传 `DWGC_v0937.bin` 1,175,920 B、CRC32 `1140704464` 双端一致，返回 HTTP 200。桌面版 v0.1.7 构建通过，QML 无报错。
- **未做/边界**：手机真机安装与目视验收（ADB 无设备，需用户手动装包）；纯 AP HTTP OTA 仅 v0.9.50 纯 AP 固件支持，OneNET 版继续用平台属性 OTA；v0.9.50 未重编 OneNET 版（不改动已验证的 M33/云端 OTA 基线）。旧 M32/M33 实测结论仍指各自当时固件与 App v0.1.6，达标判定不变。'''
),
])

# changelog
edit(r'D:\DWGC\docs\代码变更记录.md', [
('**项目**：无线体感游戏摇杆系统　**最后更新**：2026-12-17 深夜（固件 **v0.9.49 已烧板 / ch11 / ONENET_ENABLE=0**；手机端 APK v0.1.6）',
 '**项目**：无线体感游戏摇杆系统　**最后更新**：2026-12-18 上午（固件 **v0.9.50 纯 AP 已烧板 / ch11 / ONENET_ENABLE=0**；手机端 APK v0.1.7；OneNET v0.9.49 仅归档）'),
('**v0.1.5/v0.1.6**：`udpclient` 增加 50 ms 独立看门狗 `onWatchdog()`（阈值 1.2 s），状态翻转 `qInfo` 打 `DWGC_STATE GREEN/RED <epoch_ms>`。',
 '**v0.1.5/v0.1.6**：`udpclient` 增加 50 ms 独立看门狗 `onWatchdog()`（阈值 1.2 s），状态翻转 `qInfo` 打 `DWGC_STATE GREEN/RED <epoch_ms>`。**v0.1.7**：新增字段/方法 `rawLx..rawTrig`、`configStatus`、`otaStatus` 等与 `backupConfig()/restoreConfig()/refreshRaw()/resetExtremes()/applyCalibration()/zeroCalibration()/refreshFirmwareFiles()/startFirmwareUpgrade()`；0xAB/0xAC 整包档案读槽/写槽，备份 JSON `schema=dwgc.backup.v1` 写 `Android/media/com.dwgc.mobile/dwgc_backup.json`，恢复后逐槽写回并切回 `activeProfile`；校准时 250 ms 轮询 field 11..15，field 10 发 1/2/3；OTA 用 `QHttpMultiPart` POST `http://<ip>/api/ota?size=&crc32=&name=`，扫描 `Android/media/com.dwgc.mobile/*.bin` 并校验 >4096 B 且首字节 0xE9；首次连上（首条 0xA9 或首条心跳且未 connected）立即 `refresh()`；`DWGC_LOCAL_PORT` 环境变量可覆盖本机监听端口（测试用）。'),
('- 构建/签名/使用细节见 `android/README.md`；当前产物 `android/dist/DWGC_Mobile_v0.1.6.apk`（arm64-v8a，debug 证书，versionName 0.1.6 / versionCode 7）；历史包 v0.1.0—v0.1.5 保留在同目录。',
 '- 构建/签名/使用细节见 `android/README.md`；当前产物 `android/dist/DWGC_Mobile_v0.1.7.apk`（arm64-v8a，debug 证书，versionName 0.1.7 / versionCode 8，55,726,566 B，SHA256 `61C9D7BAC9DF35971BE7B32FA58F380FC812963ADA2DFE6BA4278DEA7429521A`）；历史包 v0.1.0—v0.1.6 保留在同目录。v0.1.7 新增 `android/AndroidManifest.xml`（`usesCleartextTraffic=true`，允许访问本地 `http://192.168.4.1/api/ota`），`CMakeLists.txt` 升 0.1.7/code 8 并设置 `QT_ANDROID_PACKAGE_SOURCE_DIR`。\n- `Main.qml`（v0.1.7）：新增「配置备份/恢复」「校准引导」「固件升级」三张卡，顶部 `calStep/calBusy/otaConfirm` 状态；`Component.onCompleted` 额外 `link.refreshFirmwareFiles()`。'),
('> 倒序排列，最新的在最前。每条格式固定：平台 → 文件位置 → 改前 → 改后 → 原因 → 影响 → 验证。\n\n',
'''> 倒序排列，最新的在最前。每条格式固定：平台 → 文件位置 → 改前 → 改后 → 原因 → 影响 → 验证。

### 2026-12-18 上午　固件 **v0.9.50（纯 AP）** + App **v0.1.7**：手机端三项闭合（配置备份/恢复、校准引导、本地 HTTP OTA）

- **平台**：ESP32-S3 固件（`firmware/DWGC_Joystick/config.h`、`DWGC_Joystick.ino`）+ Qt for Android App（`android/DWGC_Mobile/{CMakeLists.txt,udpclient.h,udpclient.cpp,Main.qml,android/AndroidManifest.xml}`）。
- **改前**：任务书功能条款①手机端三项均缺——四套档案只能逐参数改，无整包导出/恢复；校准只能串口 `c/z`，手机看不到 raw mV 也不能触发；纯 AP 固件没有 OTA 通道（OTA 只在 OneNET 版走云端属性）。
- **改后（固件）**：`config.h` 升 `FW_VERSION "v0.9.50"` / `FW_VER_NUM 950`，新增 `CFG_XFER_REQ_MAGIC 0xAB`、`CFG_XFER_RSP_MAGIC 0xAC`、`AP_OTA_PORT 80`；`0xA8/0xA9` 扩 `field=10`（写校准命令 1 清极值 / 2 一键校准 / 3 只重取中位；成功 0，无采样/中线不合理 4）与 `field=11..15`（只读最新帧五路 raw mV LX/LY/RX/RY/TRIG）；UDP 收包缓冲扩到 128 B。新增 `handleCfgXfer()`：`AB seq op slot len [payload]` / `AC seq op slot status len [payload]`，op=1 读 p1..p4、op=2 写槽（校验 magic/ver/CRC16/`calSane`，写 NVS 时自增 seq 并重算 CRC，不改运行参数与 `g_profType`；status 0 成功/1 包或 CRC 或版本错/2 合理性失败/3 空槽/4 NVS 写失败/5 槽号越界）。抽出 `clearExtremes()`、`runCalibFromLatest(bool)` 供串口 `c/z/r` 与 App 共用，并修正落盘顺序为 `zeroBaseSnapshot()` → `saveParams()` →（已归档时）`profileSave(g_profType)`，避免新零点未进 A/B 与档案槽。纯 AP `#if !ONENET_ENABLE` 增加 `WebServer` 80 端口：`setup()` 调 `apOtaBegin()`、`loop()` 调 `apOtaLoop()`；`GET /api/ota/status` 返回版本/状态/got/size/crc32，`POST /api/ota?size=&crc32=&name=` 接收 multipart 字段 `firmware`，回调分块 `Update.write()` 并累计 `esp_rom_crc32_le`，结束时核对长度与 CRC32，不符 `Update.abort()` 旧固件继续运行，全对 `Update.end(true)` 后延迟 1.5 s 重启。
- **改后（App v0.1.7）**：`CMakeLists` 0.1.7 / versionCode 8，新增 `android/AndroidManifest.xml` 加 `usesCleartextTraffic=true`；`udpclient` 增加 0xAB/0xAC 读槽/写槽状态机、JSON 备份（`schema=dwgc.backup.v1`、`profiles.p1..p4` 184 hex 或 null、`activeProfile`，路径 `Android/media/com.dwgc.mobile/dwgc_backup.json`）、恢复校验并逐槽写回 + `setProfile(active)`；校准 250 ms 轮询 raw 五路 + field 10；OTA 扫描 `*.bin` 校验首字节 `0xE9`/大小、自实现 IEEE CRC32、`QHttpMultiPart` 上传并映射进度，60 s 超时；首次连上立即 `refresh()`；新增 `DWGC_LOCAL_PORT` 仅测试用端口覆盖。`Main.qml` 增加三张功能卡（备份/恢复、校准步骤 0–4、固件列表与两次点击确认升级）。
- **原因**：补齐任务书功能条款①手机端三项缺口；纯 AP 本地 HTTP OTA 不增加 OneNET 固件 Flash 占用，保留 v0.9.49 云端基线不动。
- **影响**：板上固件改为纯 AP v0.9.50，当前无 OneNET 联网遥测；需要云端 M33/OneNET OTA 复现时回烧归档 `DWGC_Joystick_v0949_onenet.bin`。`c/z` 成功后会同时写 A/B 与当前已归档档案槽。App 三项只对 v0.9.50 纯 AP 生效；旧 v0.9.49 不支持 0xAB/AC、field 10/11..15、/api/ota。手机真机待装 APK 目视验证。
- **验证**：固件 `arduino-cli compile --fqbn esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=cdc,FlashSize=8M,EraseFlash=none --output-dir D:\\DWGC\\_audit\\build_v0950_ap D:\\DWGC\\firmware\\DWGC_Joystick` 通过（编译日志 `_audit/build_v0950_ap.log`：Sketch 1,080,937 B / 82%，RAM 95,972 B / 29%；bin 1,081,184 B，SHA256 `D3E9F000C43C55997C1B6E2EDEB3A03D291623A165BA9F21D6FFA73567CDD1A1`，CRC32 `3516729251`，首字节 0xE9）；归档 `firmware/_build_v0946/DWGC_Joystick_v0950.bin` 并覆盖 `DWGC_Joystick.ino.bin`；COM15 `esptool --before no-reset --after hard-reset write-flash 0x10000` 成功 `Hash of data verified`（`_t/flash_v0950.log`），重启回 COM16，串口 `i` 得 `# IP=192.168.4.1 clients=0 heap=187440 | sta=-(254) mqtt=0`，`hz=200 dt_us avg=4999`。App Android 构建 `BUILD SUCCESSFUL`（`_audit/app_v017_build_final.log`），zipalign + apksigner 签名并通过 `apksigner verify`，产物 `android/dist/DWGC_Mobile_v0.1.7.apk`（55,726,566 B，SHA256 `61C9D7BAC9DF35971BE7B32FA58F380FC812963ADA2DFE6BA4278DEA7429521A`）；桌面构建与 QML 运行无报错；PC 模拟设备联调 `_audit/test_app_v017/test.log` 输出 `ALL PASS`（备份 3/4 套 772 B → 恢复逐字节一致并切回档案 2；raw 1650/1660/1670/1640/1700；校准 cmd1/cmd2 result=0；OTA 上传 `DWGC_v0937.bin` 1,175,920 B、CRC32 1140704464 一致返回 HTTP 200）。改前备份：`_audit/backup_before_v0950_app/`。

'''),
])

# serial manual
p = Path(r'D:\DWGC\docs\串口指令手册.md'); s = p.read_text(encoding='utf-8')
old6 = '12-17 深夜 v0.9.49：滤波改 3 点滑动平均+一阶低通（α≈0.780、τ=3.3 ms、总群延迟 6.41 ms）；四套出厂预设 p2 精准 90→73 mV（默认 5%）。'
assert old6 in s
s = s.replace(old6, old6 + ' **12-18 v0.9.50（纯 AP）**：`c`/`z` 成功后落盘顺序修正（先零点快照再 `saveParams`，已归档时同步 `profileSave` 当前槽）；手机 `0xA8` field 10 与串口共用同一校准实现，并新增 0xAB/0xAC 档案整包读写与本地 `POST /api/ota`（非串口指令，见 `docs/测试手册.md` T12）。', 1)
s = s.replace('# DWGC 串口指令手册（固件 v0.9.49）', '# DWGC 串口指令手册（固件 v0.9.50 纯 AP）', 1)
old52 = '- **`c` 会连极值一起写**。极值只认“本次上电后真正推到的端点”，上电没把每根轴推到底就按 `c`，会把实测端点退回标称 0/3100 mV——等于把标定做坏一次。只想修中位，用 `z`。'
assert old52 in s
s = s.replace(old52, old52 + '\n- **v0.9.50 落盘修正**：`c`/`z` 成功后先写零点快照 `zeroBaseSnapshot()` 再 `saveParams()`，若当前档案已归档（`g_profType>=1`）再 `profileSave(g_profType)`，使新零点同时进入 A/B 快照与当前档案槽；旧版顺序可能重启后丢新零点。', 1)
p.write_text(s, encoding='utf-8', newline='\n'); print('OK serial manual')

# test manual
p = Path(r'D:\DWGC\docs\测试手册.md'); s = p.read_text(encoding='utf-8')
needle = '***\n\n## 4 数据命名与统计口径'
assert needle in s
block = '''### T12　App v0.1.7 三项功能（配置备份/恢复、校准引导、本地 HTTP OTA）　← 12-18 代码与 PC 模拟联调通过，手机真机待走查

| 项 | 内容 |
|---|---|
| 前置 | 板子已烧 **v0.9.50 纯 AP**（`firmware/_build_v0946/DWGC_Joystick_v0950.bin`），串口横幅版本为 v0.9.50；手机装 `android/dist/DWGC_Mobile_v0.1.7.apk` 并连 `DWGC-AP`。手机与电脑不要同时抢 192.168.4.2。 |
| ① 配置备份/恢复 | App 顶部确认绿点与版本 `v0.9.50`。先把 p1/p2/p3 设为可区分参数（如不同死区 mV/模式），点「备份到 JSON」→ 日志显示写入 `dwgc_backup.json`；改乱某槽后点「从 JSON 恢复」→ 各槽参数恢复、自动切回备份时 `activeProfile` 对应档案，串口 `P` 回读一致。备份文件路径 `Android/media/com.dwgc.mobile/dwgc_backup.json`。 |
| ② 校准引导 | 点「开始校准引导」：步骤 1 回中看五路 raw mV 约 1650 mV 上下并随摇杆动作变化；点下一步发送「清空极值」→ 按提示把左右摇杆推到四角、扳机前后推到底；回中后点「完成一键校准」（等价串口 `c`），成功后退出轮询并刷新；另可试「仅重取中位」（等价 `z`）。串口 `v`/`e` 可核对标定结果；重启一次确认新零点仍保留（v0.9.50 落盘顺序修复）。 |
| ③ 本地 HTTP 固件升级 | 把待升级的 `.bin` 放到 `Android/media/com.dwgc.mobile/`（注意不要放当前同版本测试以外的误包），App 点「刷新列表」选中并两次点击确认升级 → 进度条上行、设备短暂停遥测/红点、约数秒后重启回绿，顶部固件版本变为目标版本；若故意传错 CRC/截断（桌面测试或改包名）应返回失败且版本不变。升级包必须含 v0.9.50 协议或更高（建议先拿同版 v0.9.50 自升级演练）。 |
| 产出 | 手机截图：备份前后参数页、恢复后页、校准三步、升级前后版本号；`logcat` 中 `DWGC_STATE` 与 App 日志；必要时串口 `P`/`v` 截图。 |
| 12-18 已完成证据 | 固件编译与烧板：`_audit/build_v0950_ap.log`、`_t/flash_v0950.log`；串口 `i` 回 `# IP=192.168.4.1 clients=0 heap=187440 \\| sta=-(254) mqtt=0`。PC 模拟设备联调 `_audit/test_app_v017/test.log`：备份 3/4 套（p4 空槽 null）772 B、恢复 p1..p3 逐字节 `match_export=True` 并切回档案 2、五路 raw mV 1650/1660/1670/1640/1700、校准 val=1/2 `result=0`、HTTP OTA 上传 `DWGC_v0937.bin` 1,175,920 B / CRC32 1140704464 双端一致返回 200，结果 `ALL PASS`。**注意：以上为 PC 模拟设备 + 桌面 App/测试程序结果，不等于手机真机目视验收。** |
| 边界/注意 | HTTP OTA 只在纯 AP v0.9.50 生效（`ONENET_ENABLE=0`）；OneNET 版用平台属性 OTA，v0.9.50 未编 OneNET 版。APK v0.1.7 用调试证书签名。升级前保持板子供电与 Wi-Fi 稳定，上传失败旧分区继续运行（串口仍是原版本）。 |

***

## 4 数据命名与统计口径'''
s = s.replace(needle, block, 1)
p.write_text(s, encoding='utf-8', newline='\n'); print('OK test manual')
