# -*- coding: utf-8 -*-
import shutil, os

def backup(path, bak):
    if not os.path.exists(bak):
        shutil.copy2(path, bak)

def rep(s, old, new, name, count=1):
    n = s.count(old)
    assert n == count, (name, n, old[:70])
    return s.replace(old, new)

# ---- 串口指令手册 ----
F = r'D:\DWGC\docs\串口指令手册.md'
backup(F, r'D:\DWGC\_audit\串口指令手册_before_v0949.md')
s = open(F, encoding='utf-8').read()
s = rep(s, '# DWGC 串口指令手册（固件 v0.9.48）', '# DWGC 串口指令手册（固件 v0.9.49）', '手册标题')
s = rep(s, '12-17 更新到 v0.9.48：v0.9.46 起 `ONENET_ENABLE` 默认 0（纯 AP）、v0.9.47 固定 ch11；**新增大写 `C`（清空当前槽）与 `S`（恢复四套出厂预设）**。',
        '12-17 更新到 v0.9.48：v0.9.46 起 `ONENET_ENABLE` 默认 0（纯 AP）、v0.9.47 固定 ch11；**新增大写 `C`（清空当前槽）与 `S`（恢复四套出厂预设）**。12-17 深夜 v0.9.49：滤波改 3 点滑动平均+一阶低通（α≈0.780、τ=3.3 ms、总群延迟 6.41 ms）；四套出厂预设 p2 精准 90→73 mV（默认 5%）。',
        '手册变更说明')
s = rep(s, '`S`（v0.9.48）：把 p1–p4 一次性恢复为出厂差异化预设（竞速 60/精准 90/格斗 105/自定义 75，均双模 mode=0）',
        '`S`（v0.9.48；v0.9.49 预设改为竞速 60/精准 73/格斗 105/自定义 75，均双模 mode=0）',
        '手册S说明')
s = rep(s, '# DWGC joystick v0.9.48 | S3 | Fs=200 Hz Fp=100 Hz | alpha=0.510 tau=7.0 ms Gd=4.8 ms | ...',
        '# DWGC joystick v0.9.49 | S3 | Fs=200 Hz Fp=100 Hz | alpha=0.780 tau=3.3 ms MA=3 Gd=6.4 ms GdE=1.41 | ...',
        '手册横幅示例')
s = rep(s, '- `alpha/tau/Gd` 是滤波实际生效值（α=0.510、τ=7.0 ms、群延迟 4.8 ms），与报告口径一致。',
        '- `alpha/tau/MA/Gd/GdE` 是滤波实际生效值：v0.9.49 起 α≈0.780、τ=3.3 ms、3 点滑动平均、组合总群延迟 Gd≈6.4 ms（其中 EMA 分量 GdE≈1.41 ms，MA 分量 5.0 ms），与报告口径一致。旧 v0.9.27—v0.9.48 的 `alpha=0.510 tau=7.0 ms Gd=4.8 ms` 为单级 EMA 历史口径。',
        '手册横幅说明')
open(F, 'w', encoding='utf-8', newline='').write(s)
print('saved', F)

# ---- 代码变更记录 ----
F = r'D:\DWGC\docs\代码变更记录.md'
backup(F, r'D:\DWGC\_audit\代码变更记录_before_v0949.md')
s = open(F, encoding='utf-8').read()
s = rep(s, '**项目**：无线体感游戏摇杆系统　**最后更新**：2026-12-17 晚（固件 **v0.9.48 已烧板 / ch11 / ONENET_ENABLE=0**；手机端 APK v0.1.6）',
        '**项目**：无线体感游戏摇杆系统　**最后更新**：2026-12-17 深夜（固件 **v0.9.49 已烧板 / ch11 / ONENET_ENABLE=0**；手机端 APK v0.1.6）',
        '变更记录头')
entry = '''### 2026-12-17 深夜　固件 **v0.9.49**：3 点滑动平均+一阶低通组合滤波、默认档死区 73 mV（任务书硬缺口两项）

- **平台**：Arduino / ESP32-S3 固件（`firmware/DWGC_Joystick/`）。
- **文件与位置**：`config.h` `FILTER_MA_WIN 3`、`FILTER_TAU_MS 3.3f`、`FW_VERSION "v0.9.49"` / `FW_VER_NUM 949`；`joystick_core.h` `JsFilter` 增 `float ma[6][3]` 与 `uint8_t ma_idx`、声明 `js_ma_group_delay_ms()`；`joystick_core.c` `js_filter_reset()`/`js_filter_update()` 改为先 3 点环形滑动平均再 EMA；`DWGC_Joystick.ino` `kProfilePresets` p2 90.0f→73.0f、启动横幅与两处 OLED 版本串升 v0.9.49 并打印 `MA=%d Gd=%.1f ms GdE=%.2f`。
- **改前**：任务书 1(3) 写「滑动平均+一阶低通组合」，实机只有单级 EMA（τ=7.0 ms、α≈0.510、Gd 4.80 ms）；任务书写默认死区 5%，默认档案 2 为 90 mV≈6.2%。
- **改后**：组合滤波 τ=3.3 ms → α=1−exp(−5/3.3)≈0.7802；3 点滑动平均群延迟 (3−1)/2×5=5.0 ms，EMA 群延迟 (1−α)/α×5≈1.41 ms，总群延迟 6.41 ms（≤7 ms）；p2 精准默认死区 73 mV（73/1450≈5.03%），四套预设 60/73/105/75 mV。
- **原因**：闭合按《选题任务书》判定的两项功能硬缺口（用户确认优先级：先固件一次改动闭合两项，再手机 App 三项）。
- **影响**：阶跃响应由「首拍 51%」变为 3 拍 26.0%→57.7%→90.7%，总群延迟增加约 1.6 ms，换来 MA 对高频噪声的预抑制；旧单级 EMA 数据保留为历史对照。NVS 里旧四套预设需串口 `S` 覆盖，新固件单独烧录不会自动改已存预设。
- **验证**：arduino-cli 增量编译通过（Sketch 1,034,325 B / 78%，RAM 95,268 B / 29%），bin `firmware/_build_v0946/DWGC_Joystick_v0949.bin` 1,034,576 B，SHA256 `B8164E1A64EDB3BC24724FE887D491C2806717EAA47515E52BAE1E4E5C9D6589`，bin 内含 `v0.9.49` 不含 `v0.9.48`；COM15 `esptool --before no_reset --after watchdog-reset write-flash 0x10000` 烧录 `Hash of data verified`（`_t/flash_v0949.log`）；串口 COM16 `S` → `P` 回读四套 `60/73/105/75`，切 `2` 回显 `switched to 2 ... dz=73`，`x` 阶跃 2000 点 / 间隔 5.000 ms（`_t/v0949_verify.log`、`_t/w0_m8_step_v0949.csv`）：首拍 26.00%、第二拍 57.70%、第三拍 90.70%、到 90% 9.91 ms、稳态 1.0000，面积法群延迟 6.39 ms（升）/ 6.34 ms（降）。宿主机 gcc 对 `joystick_core.c` 数值自测一致（`_audit/filter_test_v0949`）。

'''
s = rep(s, '### 2026-12-17 晚　固件 **v0.9.48**：串口 `C`/`S` 恢复能力 + App **v0.1.6**（含 T11③ 实测收尾）',
        entry + '### 2026-12-17 晚　固件 **v0.9.48**：串口 `C`/`S` 恢复能力 + App **v0.1.6**（含 T11③ 实测收尾）',
        '插入 v0.9.49 条目')
open(F, 'w', encoding='utf-8', newline='').write(s)
print('saved', F)

# ---- 测试手册 顶部版本 ----
F = r'D:\DWGC\docs\测试手册.md'
backup(F, r'D:\DWGC\_audit\测试手册_before_v0949.md')
s = open(F, encoding='utf-8').read()
s = rep(s, '> 最后更新：2026-12-17 晚（M32 T11①②③ 全部通过；固件 v0.9.48 / ch11，App v0.1.6）',
        '> 最后更新：2026-12-17 深夜（M32 T11①②③ 全部通过；固件 **v0.9.49** / ch11，App v0.1.6；v0.9.49 已闭合滤波与默认死区两项，实测见 `docs/验收规格台账.md` M6/M8）',
        '测试手册头')
open(F, 'w', encoding='utf-8', newline='').write(s)
print('saved', F)