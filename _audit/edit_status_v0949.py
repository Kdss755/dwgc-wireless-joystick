# -*- coding: utf-8 -*-
import shutil, os
F = r'D:\DWGC\docs\项目状态.md'
BAK = r'D:\DWGC\_audit\项目状态_before_v0949.md'
if not os.path.exists(BAK):
    shutil.copy2(F, BAK)
s = open(F, encoding='utf-8').read()

def rep(s, old, new, name):
    n = s.count(old)
    assert n == 1, (name, n, old[:70])
    return s.replace(old, new)

s = rep(s,
    '> 最后更新：2026-12-17 晚（板上固件 **v0.9.48 / ch11 / `ONENET_ENABLE=0`** 已烧；手机端 APK **v0.1.6**）。',
    '> 最后更新：2026-12-17 深夜（板上固件 **v0.9.49 / ch11 / `ONENET_ENABLE=0`** 已烧；手机端 APK **v0.1.6**）。**v0.9.49 闭合任务书两项硬缺口**：滤波改 3 点滑动平均+一阶低通（τ=3.3 ms、理论 Gd 6.41 ms、实测 6.39/6.34 ms、首拍 26.0%/二拍 57.7%/三拍 90.7%、t90 9.91 ms）；p2 默认死区 90→73 mV（5.03%）。bin SHA256 `B8164E1A…D6589`，`S` 恢复后 `P` 回读 60/73/105/75 mV，切 `2` 生效，证据 `_t/v0949_verify.log`、`_t/w0_m8_step_v0949.csv`。任务书功能缺口只剩手机端三项（校准引导/固件升级/配置备份恢复）。',
    '状态-L7')
s = rep(s,
    'App v0.1.4 修滑条被 5 s 回读拉回；v0.1.5/v0.1.6 改为 50 ms 独立看门狗、阈值 1.2 s，状态翻转输出 `DWGC_STATE GREEN/RED <epoch_ms>`。',
    'App v0.1.4 修滑条被 5 s 回读拉回；v0.1.5/v0.1.6 改为 50 ms 独立看门狗、阈值 1.2 s，状态翻转输出 `DWGC_STATE GREEN/RED <epoch_ms>`。**12-17 深夜 v0.9.49**（`_build_v0946/DWGC_Joystick_v0949.bin`，1,034,576 B，SHA256 `B8164E1A64EDB3BC24724FE887D491C2806717EAA47515E52BAE1E4E5C9D6589`）：滤波 `js_filter_update` 先 3 点均值再 EMA（`FILTER_MA_WIN 3`、`FILTER_TAU_MS 3.3f`、α≈0.7802），总群延迟 6.41 ms；`kProfilePresets` p2 精准 90→73 mV；`config.h`/横幅/OLED 版本串统一 v0.9.49。',
    '状态-L9')
s = rep(s,
    '| `FILTER_TAU_MS` / `SAMPLE_HZ` | 7.0 ms @ 200 Hz → α≈0.510，群延迟 Gd≈4.8 ms | v0.6 起由 τ 反算 α，M8 要求 Gd ≤7 ms；旧的 23 ms / α=0.35 是 F407 100 Hz 下的值，已作废 |',
    '| `FILTER_TAU_MS` / `SAMPLE_HZ` | **v0.9.49：`FILTER_MA_WIN 3` + `FILTER_TAU_MS 3.3f` @ 200 Hz → α≈0.7802**，总群延迟 Gd=5.0+1.41=6.41 ms（实测 6.39/6.34 ms） | 旧单级 EMA 7.0 ms/α≈0.510/Gd 4.8 ms 为 v0.9.27—v0.9.48 历史对照；M8 要求 Gd ≤7 ms；预研 23 ms / α=0.35 是 F407 100 Hz 下的值，已作废 |',
    '状态-L169')
old358 = '| "板子跑的是最新固件 v0.9.48" | **是**：v0.9.45 四套预设 → v0.9.46 `ONENET_ENABLE` 默认 0 → v0.9.47 固定 ch11 → v0.9.48 加 `C`/`S`；bin `_build_v0946/DWGC_Joystick_v0948.bin` 1,034,384 B，SHA256 `CE78DBB991902B9900105ADEC55A33092BC92D571D1FFAEB80557A8CCAE2222D`，已烧板 | `firmware/_build_v0946/`、`_t/flash_v0948.log` |'
new358 = '| "板子跑的是最新固件 v0.9.49" | **是**：v0.9.45 四套预设 → v0.9.46 `ONENET_ENABLE` 默认 0 → v0.9.47 固定 ch11 → v0.9.48 加 `C`/`S` → **v0.9.49 组合滤波 + p2 死区 73 mV + 版本串统一**；bin `_build_v0946/DWGC_Joystick_v0949.bin` 1,034,576 B，SHA256 `B8164E1A64EDB3BC24724FE887D491C2806717EAA47515E52BAE1E4E5C9D6589`，已烧板并 `S/P/2/x` 验证 | `firmware/_build_v0946/`、`_t/flash_v0949.log`、`_t/v0949_verify.log` |'
s = rep(s, old358, new358, '状态-L358')
s = rep(s,
    '| "死区 120 mV ≈ 3.6% 满量程" | 按 1450 mV 正向跨度算是 **8.3%**，超出 M6 的 3—8% 上限；现 75 mV ≈ 5.2% | `config.h` / M6 |',
    '| "死区 120 mV ≈ 3.6% 满量程" | 按 1450 mV 正向跨度算是 **8.3%**，超出 M6 的 3—8% 上限；v0.9.49 默认档案 2 为 73 mV≈5.03%，四套预设 60/73/105/75 mV | `config.h` / M6 |',
    '状态-L356')
open(F, 'w', encoding='utf-8', newline='').write(s)
print('saved', F)
for ln in s.splitlines():
    if '最后更新' in ln or '板子跑的是最新固件' in ln or 'FILTER_TAU_MS' in ln:
        print(ln[:220])