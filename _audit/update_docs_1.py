# -*- coding: utf-8 -*-
from pathlib import Path
import sys

def edit(path, pairs):
    p = Path(path)
    s = p.read_text(encoding='utf-8')
    for old, new in pairs:
        if old not in s:
            print('MISSING in', path, ':', old[:60].replace('\n','\\n'))
            sys.exit(1)
        s = s.replace(old, new, 1)
    p.write_text(s, encoding='utf-8', newline='\n')
    print('OK', path)

# ---------- root README ----------
edit(r'D:\DWGC\README.md', [
(
'APK v0.1.6：50 ms 独立看门狗、1.2 s 判红并输出 `DWGC_STATE` 状态日志；构建说明见 `android/README.md`。',
'APK v0.1.7：在 v0.1.6 看门狗/DWGC_STATE 基础上补三处任务书功能——① 四套档案本地 JSON 备份/恢复（`Android/media/com.dwgc.mobile/dwgc_backup.json`，走 `0xAB/0xAC` 整包传输）；② 校准引导（三步向导：回中看 raw mV → 清极值扫满行程 → 回中一键校准/仅重取中位，走 `0xA8` field 10 与 field 11..15）；③ 纯 AP 本地 HTTP OTA（`POST /api/ota` 上传 `.bin`，固件 v0.9.50 边写 inactive 分区边累计 CRC32，长度/CRC 不符即放弃不切分区）。固件 **v0.9.50 纯 AP**（`ONENET_ENABLE=0`，1,081,184 B，SHA256 `D3E9F000…CDD1A1`，CRC32 `3516729251`）已烧当前板；OneNET 云端联调仍用归档的 v0.9.49 联网版（1,180,320 B）。构建说明见 `android/README.md`。'
),
(
'| **扳机线性度（12-13 两轮）** | 60° 机械全行程五点，对直线最大偏差 **0.58% / 0.64% FS**，上报取差者（M10） |',
'| **App 三项功能联调（v0.1.7 + 固件 v0.9.50，12-18）** | PC 模拟设备联调全过（`_audit/test_app_v017/test.log`）：四套档案 JSON 备份 3 套 + 1 空槽 → 恢复逐字节一致并切回档案 2；五路 raw mV 1650/1660/1670/1640/1700；校准命令 val=1/2 应答 `result=0`；HTTP OTA 上传 1,175,920 B、CRC32 `1140704464` 双端一致。桌面版 v0.1.7 界面 QML 无报错；v0.9.50 纯 AP 烧板 `Hash of data verified`，串口 `i` 回 `# IP=192.168.4.1 clients=0 heap=187440 | sta=-(254) mqtt=0`，`hz=200`。**手机真机目视验收待用户装 APK 后按测试手册 T12 补测** |\n| **扳机线性度（12-13 两轮）** | 60° 机械全行程五点，对直线最大偏差 **0.58% / 0.64% FS**，上报取差者（M10） |'
),
])

# ---------- project status ----------
s = Path(r'D:\DWGC\docs\项目状态.md').read_text(encoding='utf-8')
needle = '> 最后更新：2026-12-17 深夜（当前板上固件'
assert needle in s
block = '''> 最后更新：2026-12-18 上午（当前板上固件 **v0.9.50 纯 AP / `ONENET_ENABLE=0`** 已烧：`firmware/_build_v0946/DWGC_Joystick_v0950.bin`，1,081,184 B，SHA256 `D3E9F000C43C55997C1B6E2EDEB3A03D291623A165BA9F21D6FFA73567CDD1A1`，CRC32 `3516729251`；手机端 APK **v0.1.7** `android/dist/DWGC_Mobile_v0.1.7.apk` 55,726,566 B，SHA256 `61C9D7BA…529521A`）。
>
> **12-18 App 三项闭合（任务书功能条款最后一组缺口）**：① 配置备份/恢复本地 JSON —— 固件新增 `0xAB/0xAC` 整包档案读写（92 B `ParamBlob`，固件复核 magic/ver/CRC16/合理性，写 p1..p4 槽且不改当前运行态；App 写 `Android/media/com.dwgc.mobile/dwgc_backup.json`，恢复后自动切回 `activeProfile`）；② 校准引导 —— `0xA8` field 10 下发 1 清极值 / 2 一键校准 / 3 只重取中位，field 11..15 只读五路 raw mV，App 做三步向导 UI；串口 `c`/`z` 与手机共用 `runCalibFromLatest()`，并修正为先 `zeroBaseSnapshot()` 再 `saveParams()`（原先新零点未落 A/B 与档案槽）；③ 固件升级 —— 纯 AP 模式新增 `WebServer` 80 端口 `POST /api/ota`（multipart + `size`/`crc32` 查询参数），边上传边写 inactive 分区并累计 CRC32，长度/CRC 不符 `Update.abort()` 不切分区，成功 `Update.end(true)` 后 1.5 s 重启；App 从 `Android/media/com.dwgc.mobile/*.bin` 选包上传。**验证**：固件 arduino-cli 编译通过（Flash 1,080,937 B / 82%，RAM 95,872→95,972 B / 29%），COM15 `write-flash 0x10000` 烧录 `Hash of data verified`（`_t/flash_v0950.log`），串口 `i` 回 `sta=-(254) mqtt=0` 且 `hz=200` 稳定；App 桌面端构建通过、QML 无报错，PC 模拟设备联调 `_audit/test_app_v017/test.log` 全过（备份 3/4 套、恢复逐字节一致并切回档案 2、raw 五路、校准应答、HTTP OTA 1,175,920 B CRC32 一致）。**尚未做手机真机目视验收**（本机 ADB 无设备），装 `DWGC_Mobile_v0.1.7.apk` 后按 `docs/测试手册.md` T12 走一遍即可。**待办**：M14 5 m 丢包复测/定稿、设计报告 ≥50 页、真机 T12 目视记录；任务书功能条款缺口现全部闭合（只剩报告页数）。**旧 M32/M33 实测结论仍对应 v0.9.48/v0.1.6，不因本次新增功能改判**。
>
> **12-17 历史快照**（当时板上固件'''
s = s.replace(needle, block, 1)
Path(r'D:\DWGC\docs\项目状态.md').write_text(s, encoding='utf-8', newline='\n')
print('OK project status')

# ---------- ledger ----------
edit(r'D:\DWGC\docs\验收规格台账.md', [
(
'**最后更新**：2026-12-18（接入第 39 批：T11③ 通过，M32 改判达标；空档案 `code=3`；补查 U8g2 软 `S` 无掉电写）',
'**最后更新**：2026-12-18（App 三项闭合：固件 v0.9.50 + APK v0.1.7；总账 31 项仍 26 达标 / 4 未达 / 1 部分，详见 §0.2）'
),
(
'**任务书功能条款缺口**：① 手机端三项（校准引导、固件升级、配置备份恢复）**待办（下一批）**；② 滤波组合、③ 默认死区 5% 已于 12-17 深夜 v0.9.49 闭合；④ 设计报告正文 ≥50 页尚未写（用户明确暂缓）。',
'''**任务书功能条款（非指标行）缺口**：① 手机端三项（校准引导/固件升级/配置备份恢复）**已于 12-18 在固件 v0.9.50 + APK v0.1.7 实现并通过 PC 模拟设备/桌面端联调**（见 §0.2；手机真机目视待装 APK 补测）；② 滤波组合、③ 默认死区 5% 已于 12-17 深夜 v0.9.49 闭合；④ 设计报告正文 ≥50 页尚未写（用户明确暂缓）。

### 0.2 v0.9.50 + APK v0.1.7 App 三项闭合（2026-12-18）
- **固件**：`firmware/_build_v0946/DWGC_Joystick_v0950.bin`（纯 AP，`ONENET_ENABLE=0`，1,081,184 B，CRC32 `3516729251`，SHA256 `D3E9F000…CDD1A1`），编译占用 Flash 1,080,937 B / 82%、RAM 95,972 B / 29%；COM15 `esptool write-flash 0x10000` 烧录 `Hash of data verified`（`_t/flash_v0950.log`）。当前板子已从 OneNET v0.9.49 切回纯 AP v0.9.50；OneNET v0.9.49 联网 bin 保留用于 M33/云端 OTA 复现。新接口：`0xAB/0xAC` 整包四套档案、`0xA8` field 10 校准 / field 11..15 raw mV、`POST /api/ota` + `GET /api/ota/status`（仅 `ONENET_ENABLE=0` 编译，不占 OneNET 固件 Flash）。
- **App**：`android/dist/DWGC_Mobile_v0.1.7.apk`（arm64-v8a，debug 证书，versionName 0.1.7 / versionCode 8，55,726,566 B，SHA256 `61C9D7D…` 完整值见 `docs/代码变更记录.md`），新增「配置备份/恢复」「校准引导」「固件升级」三张卡；Android 清单 `android/AndroidManifest.xml` 加 `usesCleartextTraffic=true`。
- **已做验证**：`_audit/test_app_v017/test.log`（PC 模拟设备：UDP 4210 模拟 0xA8/A9、0xAB/AC；HTTP :80 接收 `/api/ota` multipart 并核对 size/CRC32）— 备份 3/4 套（p4 空槽 null）→ 恢复 p1..p3 逐字节 `match_export=True` 并切回档案 2；五路 raw mV 1650/1660/1670/1640/1700；校准 val=1/2 `result=0`；OTA 上传 `DWGC_v0937.bin` 1,175,920 B、CRC32 `1140704464` 双端一致，返回 HTTP 200。桌面版 v0.1.7 构建通过，QML 无报错。
- **未做/边界**：手机真机安装与目视验收（ADB 无设备，需用户手动装包）；纯 AP HTTP OTA 仅 v0.9.50 纯 AP 固件支持，OneNET 版继续用平台属性 OTA；v0.9.50 未重编 OneNET 版（不改动已验证的 M33/云端 OTA 基线）。旧 M32/M33 实测结论仍指 v0.9.48/v0.1.6，达标判定不变。'''
),
])
