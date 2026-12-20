# -*- coding: utf-8 -*-
from pathlib import Path
import sys

p = Path(r'D:\DWGC\docs\项目状态.md'); s = p.read_text(encoding='utf-8')
needle = '> **12-18 历史快照**'
assert needle in s
block = '''> **12-20 晚 追加决定（11 dBm）**：用户拍板交付固件不保留 11 dBm 限功率。已把 `setup()` 与串口 `w` 两处 `WiFi.setTxPower(WIFI_POWER_11dBm)` 删除，恢复 ESP32-S3 默认满功率，版本升 **v0.9.52**（`FW_VER_NUM 952`）；编译通过（Flash 1,080,701 B / 82%，RAM 95,972 B / 29%；`firmware/_build_v0946/DWGC_Joystick_v0952.bin`，1,080,960 B，CRC32 `2291561793`，SHA256 `178C29AB…5321DF`，日志 `_audit/build_v0952_ap.log`）。**当前板子仍运行 v0.9.51（11 dBm）**：电脑侧串口已不在设备列表，未能烧录（`_t/flash_v0952.log`）；可把 v0.9.52 bin 放手机 `Android/media/com.dwgc.mobile/` 用 App v0.1.8 本地 OTA，或插 USB 后烧 app0 并清 otadata。20 dBm 峰值电流约 350 mA，测试时避免与手机充电共用弱 USB 集线器。TRIGGER_SPAN_MV 与 OneNET 三元组尚未拍板。
>
'''
s = s.replace(needle, block + needle, 1)
s = s.replace('**WiFi 发射功率 11 dBm 是否进交付固件待拍板**', '**WiFi 发射功率 11 dBm 已拍板撤掉（12-20）**：v0.9.52 源码删除两处限功率调用恢复默认满功率，编译通过待烧板', 1)
p.write_text(s, encoding='utf-8', newline='\n'); print('OK project status')

p = Path(r'D:\DWGC\docs\代码变更记录.md'); s = p.read_text(encoding='utf-8')
needle = '### 2026-12-20 傍晚　固件 **v0.9.51**'
assert needle in s
entry = '''### 2026-12-20 晚　固件 **v0.9.52**：按用户拍板撤掉 11 dBm 限功率（恢复默认满功率）

- **平台**：ESP32-S3 固件（`firmware/DWGC_Joystick/DWGC_Joystick.ino`、`config.h`）。
- **改前（v0.9.51）**：`setup()` 与串口 `w` 重开热点两处调用 `WiFi.setTxPower(WIFI_POWER_11dBm)`，回读 `txp=44`（11 dBm）。
- **改后（v0.9.52）**：删除两处 `WiFi.setTxPower(WIFI_POWER_11dBm)`，不再显式设功率，恢复 ESP32-S3 默认满功率（`WiFi.getTxPower()` 应回读 80≈20 dBm）；`config.h` 升 `FW_VERSION "v0.9.52"` / `FW_VER_NUM 952`；OLED 两处与启动横幅升 v0.9.52；注释保留弱 USB/共用集线器时的临时限功率排查顺序。
- **原因**：12-20 用户拍板“不用保留 11 dBm 发射功率”；同时 12-07 `WifiDiag` 在 20 dBm + 电脑 USB 下已测 10 min 30 s 无复位，11 dBm 会让 5 m 链路余量少约 9 dB。
- **影响**：射频输出回到约 20 dBm；报文/协议/参数格式不变，App v0.1.8 无需改（`otaVersionOk` 对 952 仍为真）。20 dBm 峰值电流约 350 mA，弱 USB 口或与手机充电共用根集线器时仍可能拉塌 5 V，测试建议用独立 USB 口/供电。
- **验证**：arduino-cli 编译通过（`_audit/build_v0952_ap.log`：Sketch 1,080,701 B / 82%，RAM 95,972 B / 29%）；归档 `firmware/_build_v0946/DWGC_Joystick_v0952.bin`（1,080,960 B，首字节 0xE9，CRC32 `2291561793`，SHA256 `178C29AB5FDD00BA328E74AF8E3C561550BC89B80A36B5CA91D20956D95321DF`）。**尚未烧板**：电脑侧 COM16 不在设备列表，`esptool -p COM16` 无法打开（`_t/flash_v0952.log`）；当前板子仍是 v0.9.51。待用户用 App 本地 OTA 或插 USB 烧录后补做 `w` 回读 `txp=80` 与 5 m 连接复核。

'''
s = s.replace(needle, entry + needle, 1)
p.write_text(s, encoding='utf-8', newline='\n'); print('OK changelog')