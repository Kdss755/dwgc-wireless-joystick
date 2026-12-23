# HID 解耦实机验证 · 执行报告（2026-12-22）

> 执行对象：`D:\DWGC\TRAE-DOUBAO\豆包执行提示词_HID解耦实机验证.md`（配套 `HID解耦验证单_v0.9.57.md`、`HID解耦影响核对与重测清单.md`）
> 执行环境：本机 Windows（DESKTOP-8KOGB9C），工程目录 `D:\DWGC`，执行时间 2026-12-22 21:00—21:10（UTC+8）

---

## 一、结论

**总体：阻塞（未能进入实机验证）——被验证对象缺失。** 提示词声称"正在验证的对象"是"HID 发送从跟随 UDP 遥测节拍改成独立定时（`HID_PERIOD_US = 5000`、`copyLatestSample()`、v0.9.57）"，但本机仓库与备份区的固件源码**仍是 v0.9.56，不包含任何解耦改动**：

| 检查点 | 期望（提示词所述 v0.9.57） | 实际（本机 `D:\DWGC\firmware\DWGC_Joystick`） | 证据 |
|---|---|---|---|
| 版本号 | v0.9.57 | `config.h:216` `FW_VERSION "v0.9.56"`；`config.h:217` `FW_VER_NUM 956` | `_audit\v0957_precheck.txt` §2 |
| 独立节拍常量 | `HID_PERIOD_US = 5000` | `HID_PERIOD_US` 在固件中 **0 处命中**；全仓只在 `TRAE-DOUBAO\` 三份文档里出现 | 同上 §3、§4 |
| HID 块位置 | 独立定时、在 `if (now - tLastSend >= sendPeriod)` 之外 | 仍在大括号内：`.ino:3167` 发送判据 → `.ino:3236-3268` HID 块（`#if HID_ENABLE` → `if (g_outMode != OUT_UDP)` → `Gamepad.send()`） | 同上 §5 |
| 取样本方式 | `copyLatestSample()`，不推进 `g_rd` | HID 直接用门控内 `g_rd = wr` 之后的局部变量 `s`（`.ino:3170-3172`），无独立取样本 | 同上 §5 |
| HID 侧埋点 | 若有 `# hkey=` 可直接读明细 | `hkey` 0 处命中，无 HID 侧计时埋点 | 同上 §3 |
| 归档/备份 | `_build_v0957` / `releases\v0.9.56` 之后有新版本 | `releases\` 只有 `v0.9.55`、`v0.9.56`（纯 AP + 联网）及 `_build_v0955/_build_v0955_onenet/_build_v0956/_build_v0956_onenet`；无 `_build_v0957`；`D:\DWGC`、`D:\DWGC_backup_20261204`、`D:\DWGC_backups`、`C:\Users\Admin` 均搜不到 v0.9.57 源码 | 同上 §4、§6 |
| 源码快照一致性 | — | 工作区 5 个源文件与 `releases\v0.9.56\source\DWGC_Joystick\` SHA256 全同（说明工作区就是 v0.9.56 原样） | 同上 §10 |
| git 状态 | — | HEAD `b9c9dec`（12-22 19:55，App v0.1.10 + 固件 v0.9.56）；执行前工作区唯一未跟踪项是 `TRAE-DOUBAO/`，无 stash / 无其他分支 | 同上 §1 |

按红线 §8.3「需要改固件逻辑（含 `.ino` / `config.h` / `joystick_core.c`）时，先停下来问，得到确认才动手；允许改的只有 `tools/rtt_stats.py` 的判据阈值与证据目录里的新文件」，**本次没有改任何固件代码、没有编译烧录、没有跑任何 V-1—V-7 / R-1—R-4 实机采集**，因此本报告不给出任何实测指标；所有实机项一律标 **阻塞**，绝不拿 v0.9.56 的数据冒充 v0.9.57 的验证结果。

**阻塞项处理（§1）：已完成。** `tools/rtt_stats.py` 已按 §1 改为方案书表1 口径，并通过现有 4 份 1 m 日志回放验证；改动已记入 `docs\代码变更记录.md`，`docs\验收规格台账.md:70-71` 已标注"脚本判据已对齐方案书"。

**改动前原文**（`tools/rtt_stats.py` 第 84—87 行，提示词按 84—86 行指代）：

```python
    print("  M12  P50≤15  P95≤22  max≤35 : %s"
          % ("达标" if (p50 <= 15 and p95 <= 22 and mx <= 35) else "未达标"))
    print("  M13  σ≤4  峰峰≤20          : %s"
          % ("达标" if (sd <= 4 and pp <= 20) else "未达标"))
```

**改动后原文**（当前 `tools/rtt_stats.py` 第 88—97 行，文件头 docstring 同步升 v1.1 双口径）：

```python
    # v1.1（2026-12-22）：验收判据改为方案书表1 口径（M12 15/28/45，M13 σ8/峰峰30）；
    # 原脚本硬编码的 22/35/4/20 属于收紧目标，保留另起一行打印，不参与验收判定。
    print("  M12  P50≤15  P95≤28  max≤45 : %s   [验收判据·方案书表1]"
          % ("达标" if (p50 <= 15 and p95 <= 28 and mx <= 45) else "未达标"))
    print("  M13  σ≤8  峰峰≤30          : %s   [验收判据·方案书表1]"
          % ("达标" if (sd <= 8 and pp <= 30) else "未达标"))
    print("  M12  P50≤15  P95≤22  max≤35 : %s   [收紧目标，不参与验收判定]"
          % ("达标" if (p50 <= 15 and p95 <= 22 and mx <= 35) else "未达标"))
    print("  M13  σ≤4  峰峰≤20          : %s   [收紧目标，不参与验收判定]"
          % ("达标" if (sd <= 4 and pp <= 20) else "未达标"))
```

> ⚠️ **口径提示（需负责人裁定）**：提示词与验证单 §0 都写"现有 1 m 实测……按方案书三轮全过（max≤45）"，但用改后脚本回放原始日志，**1611 轮 max = 45.0960 ms，比 ≤45 ms 门槛高 0.096 ms，判未达标**；另外按方案书口径 M13 的「峰峰≤30」三轮为 33.4025 / 41.0735 / 44.0825 ms，**3/3 轮超限**（σ 2.28 / 2.07 / 3.33 达标）。也就是说方案书口径下 M12 是 2/3 轮通过而非 3/3，M13 峰峰仍未达（原台账的「P99≤20 达标」口径不受影响）。详见 `_audit\v1.1_rtt_stats_replay.txt`。按红线 §8.5，这里只如实记录，不放宽判据。

---

## 二、逐项判定表

| 序 | 项 | 判据 | 实测值 | 通过/失败/阻塞 | 证据文件路径 | 备注 |
|---|---|---|---|---|---|---|
| §1 | 脚本判据修正 | 84—86 行改 `15/28/45`、`σ8/峰峰30`；旧值另起行作收紧目标；记入变更记录 | 已改并回放 4 份日志；变更记录已追加；台账 70—71 已标注 | **通过** | `D:\DWGC\tools\rtt_stats.py`、`D:\DWGC\docs\代码变更记录.md`、`D:\DWGC\docs\验收规格台账.md`、`D:\DWGC\_audit\v1.1_rtt_stats_replay.txt` | 回放显示 1611 轮 max 45.0960 ms 超 45 门槛；峰峰 3/3 超 30 |
| V-0 | 编译 / 烧录 v0.9.57 | 0 error、`i` 行 `mqtt=0` 且 `fw_ver` 为新版、HID 枚举 | 未执行：源码为 v0.9.56，无解耦改动可编；COM16 被 sscom 占用读不到 `i` 行 | **阻塞** | `D:\DWGC\_audit\v0957_precheck.txt` | 未编译、未烧录、未写 `_audit\build_v0957.log` / `v0957_meta.txt`（无产物可记，不造数） |
| V-1 | HID 刷新率观测 | 静止 100±10 ms；推杆 P50≤5.5 / P95≤6.5 / max≤12 ms；跨工况 P95 差≤1 ms | 未测 | **阻塞** | 待产出 `_t\20261223-V1-*`（未生成） | 前置 V-0 未完成；另 USBPcap 未安装（见 §六） |
| V-2 | `hz` 行 dt/drop/tx | C1 tx=100±1、C2 tx=10±1、C3 tx=0；drop=0；cost≤950 µs | 未测 | **阻塞** | 待产出 `_t\20261223-V2-*`（未生成） | 串口 COM16 被 sscom 占用 |
| V-3 | 仅供电不接主机 | 0 复位、不丢秒、dt 不劣化 | 未测 | **阻塞** | 待产出 `_t\20261223-V3-*`（未生成） | 需人工接充电宝、电压电流表；且固件无 `tud_ready()` 判据 |
| V-4 | 断链 HID 跟手 / UDP 归零 | HID 跟手；UDP 五轴 0、seq 递增；≤1 帧归零 | 未测 | **阻塞** | 待产出 `_t\20261223-V4*`（未生成） | 前置 V-0；需人工推杆/观察 `joy.cpl` |
| V-5 | 模式矩阵 BOTH/HID/UDP | 三模式逐格一致，OUT_UDP 下 HID 0 条 | 未测 | **阻塞** | 待产出 `_t\20261223-V5-*`（未生成） | 前置 V-0；需 USBPcap 抓 HID |
| V-6 | 待机与深睡 | 待机 ≤12 帧/s、唤醒 ≤250 ms、深睡枚举消失 | 未测 | **阻塞** | 待产出 `_t\20261223-V6-*`（未生成） | 前置 V-0；需人工按 A 唤醒、不碰杆 |
| V-7 | M11 按键时延（双通道） | HID ≤30 ms / P95≤28 ms；设备侧子项 ≤10 ms；UDP P95≤9.64 ms | 未测 | **阻塞** | 待产出 `_t\...M11*`（未生成） | 前置 V-0；固件无 `# hkey=` 埋点，A 组需 240 fps 慢动作或另加埋点（改固件需先确认） |
| R-1 | M2 上报帧率 | 100 帧/s ±1%，缺号 0 | 未测 | **阻塞** | 待产出 `_t\20261223-R1-M2.csv`（未生成） | 前置 V-0；本机 Wi-Fi 当前连 `CQUST-M-3331`，非 `DWGC-AP` |
| R-2 | M12/M13 回归 | 方案书 15/28/45 + σ8/pp30 | 未测 | **阻塞**（§1 阻塞已解除，仍卡 V-0） | `_audit\v1.1_rtt_stats_replay.txt`（仅历史日志回放，非本轮实测） | 需 1 m、10 min、C 键贴胶带；本轮无新日志 |
| R-3 | M30 功耗 | ≤1.5 W（基线 0.771 W），C2 增幅 ≤10% | 未测 | **阻塞** | 待产出 `_t\20261223-R3-M30.txt`（未生成） | 需 USB 电压电流表人工读数 |
| R-4 | M8 群延迟 | 2000 点 / 5.000 ms；Gd 6.39/6.34 ms 量级 | 未测 | **阻塞** | 待产出 `_t\20261223-R4-M8.csv`（未生成） | 前置 V-0；需串口 `x` 与 `m8_step_capture.py` |

---

## 三、三工况关键数字对比

本轮未产生任何实测数据（被验证固件不存在，未开测）。表中"基线"列抄自提示词 §4（改前 v0.9.55/v0.9.56 口径，本轮未复测）；实测列一律"—（阻塞）"。

| 量 | C1 有客户端 | C2 无客户端 | C3 HID-only | 基线（提示词 §4，改前） |
|---|---|---|---|---|
| `tx` | —（阻塞） | —（阻塞） | —（阻塞） | 100 / 10 / — |
| `dt_us min/avg/max` | —（阻塞） | —（阻塞） | —（阻塞） | avg 5000；最差 −808/+806 µs |
| `drop` / `stall` | —（阻塞） | —（阻塞） | —（阻塞） | 0 / 0 |
| `cost` | —（阻塞） | —（阻塞） | —（阻塞） | 892—907 µs |
| HID 报告间隔（推杆 / 静止） | —（阻塞） | —（阻塞） | —（阻塞） | 推杆：改前 C1 10 ms、C2 100 ms；静止 100 ms 心跳 |
| 按键时延 M11 | —（阻塞） | —（阻塞） | —（阻塞） | UDP C1 平均 6.94 / P95 9.64 / max 10.11 ms；C2 改前缺陷 平均 53 / max 97.1 ms |
| M12 P50/P95/max | —（阻塞） | —（阻塞） | —（阻塞） | 2.09 / 5.48—6.83 / 33.65・42.09・45.10 ms |
| M13 σ / 峰峰 | —（阻塞） | —（阻塞） | —（阻塞） | σ 2.28・2.07・1.13；峰峰 33.40・41.07；P99 11.72・11.71・11.46 ms |
| 功耗 | —（阻塞） | —（阻塞） | —（阻塞） | 5.14 V × 0.15 A = 0.771 W |
| 待机 / 唤醒 | —（阻塞） | —（阻塞） | —（阻塞） | 30 s 进待机；待机唤醒 ≤250 ms；深睡唤醒 845/825/837 ms |
| 断线回中 | —（阻塞） | —（阻塞） | —（阻塞） | 212 ms；1.00—1.20 帧 |

---

## 四、失败项详情（实为阻塞项详情）

本轮没有实测失败项。阻塞链路按"现象、复现步骤、原始证据路径、初步归因、建议动作"记录如下。

### B-1（主阻塞）待验证固件 v0.9.57 不存在，无法进入 V-0

- **现象**：提示词把"独立 5 ms HID 节拍 + `copyLatestSample()`"当作已在源码中的改动，但工作区源码是 v0.9.56，HID 块仍在 UDP 发送门控内。
- **复现步骤**：
  1. `Select-String -Path D:\DWGC\firmware\DWGC_Joystick\config.h -Pattern FW_VERSION` → `"v0.9.56"`、`FW_VER_NUM 956`；
  2. `Select-String -Path D:\DWGC\firmware\DWGC_Joystick\* -Pattern 'HID_PERIOD_US|tud_ready|hkey'` → 0 命中；
  3. 读 `DWGC_Joystick.ino:3167`（`if (now - tLastSend >= sendPeriod) {`）与 `.ino:3236-3268`（HID 块完整位于大括号内）；
  4. `git -C D:\DWGC log -1` → `b9c9dec`（App v0.1.10 + 固件 v0.9.56），`git status` 执行前仅 `?? TRAE-DOUBAO/`，无 stash；
  5. 与 `firmware\releases\v0.9.56\source\DWGC_Joystick\` 五文件 SHA256 全同；全盘及备份区搜 `HID_PERIOD_US|v0.9.57` 只命中 `TRAE-DOUBAO\` 三份文档。
- **原始证据路径**：`D:\DWGC\_audit\v0957_precheck.txt`（§1—§6、§10）。
- **初步归因**：`TRAE-DOUBAO\` 三份文档（20:48—20:57 生成）是"验证方案/提示词"，对应的固件改动（核对清单 §4.0 的"前置动作 1：定参数、写 `HID_PERIOD_US`"与"3：加 HID 侧计时埋点"）尚未落到 `firmware\DWGC_Joystick\`，也没有 v0.9.57 的构建与归档。也可能改动在另一台机器/另一份拷贝上，未同步到 `D:\DWGC`。
- **建议动作**（按红线 §8.3，需要用户确认后我才能动固件）：
  - **方案 A（推荐，由我改）**：确认后我按核对清单 §4.0 + 验证单"实现前提"实现 v0.9.57（改动点：`config.h` 增加 `HID_PERIOD_US 5000` 与版本号 v0.9.57/957；`.ino` 把 HID 块移出 `if (now - tLastSend >= sendPeriod)`，改独立相位累加 5 ms 节拍、`copyLatestSample()` 取样本且不推进 `g_rd`，保留 `g_outMode != OUT_UDP`、`!g_standby`、`changed`/`HID_HEARTBEAT_MS` 判据；是否同时加 `# hkey=` 埋点请一并指示），新建 `_build_v0957`（从 `_build_v0956` 复制缓存后编译），烧录并开始 V-0。
  - **方案 B（由你/其他工具提供）**：把已改好的 v0.9.57 源码或 bin 放到 `D:\DWGC`（或告知所在位置），我直接从 V-0 接着执行。

### B-2（次要，待实机前必须解除）COM16 被串口助手占用，读不到板子 `i` 行

- **现象**：`COM16` 打开报 `Access to the path 'COM16' is denied.`，无法发 `i` 读取当前 `fw_ver` / `mqtt` 等。
- **原始证据路径**：`D:\DWGC\_audit\v0957_precheck.txt` §8（`COM16 open test: FAILED ... held by sscom pid 8932`）。
- **归因**：`sscom.5.13.1`（PID 8932，窗口标题 `sscom`）正占用 COM16；该口即板子复合设备的 CDC（`USB\VID_303A&PID_1001&MI_01`）。
- **建议动作**：实机验证开始前请手动关闭 sscom（或断开该串口），之后由脚本接管 COM16 采集 115200 日志。

### B-3（次要，V-1 / V-5 抓 HID 的前提）USBPcap 未安装

- **现象**：`tshark -D` 只列出 NPF 网卡与 ciscodump/sshdump/udpdump/wifidump，**没有 `USBPcap1`**；`C:\Program Files\USBPcap` 不存在，Wireshark `extcap` 目录无 USBPcap 可执行文件；设备管理器无 USBPcap 驱动。
- **原始证据路径**：`D:\DWGC\_audit\v0957_precheck.txt` §7。
- **归因**：Wireshark 4.6.10（`D:\Tools\Wireshark`）装了但 USBPcap 组件未安装（需单独安装 USBPcap，并依赖 Npcap）。
- **建议动作**：两条路——(a) 授权后我把 USBPcap/Npcap 安装到 D 盘（遵循"下载解压安装放 D/E 盘"，安装需管理员权限，装之前再和你确认）；(b) 不装，V-1 按提示词降级为 240 fps 手机慢动作拍"推杆 + `joy.cpl`"做定性判断，V-5 的"OUT_UDP 下 HID 0 条"改用 `joy.cpl` 观察并在报告标注方法降级。请指示选哪条。

### B-4（环境现状，记录备查）其它就绪度

- 板卡在线：`VID_303A&PID_1001` 复合设备 + `HID-compliant game controller` + `COM16` 均在（PnP 状态 OK）。
- 工具链：`D:\DWGC\_tools\arduino-cli\arduino-cli.exe` v1.6.0 可用，`esp32:esp32 3.3.10` 已装；**`esptool` 不在 PATH 也没有 python 模块**，烧录需走 `arduino-cli upload` 或先装 esptool。
- Python：系统 Python 3.13.7（`C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe`，含 pyserial 3.5、matplotlib、numpy）；本 shell 默认 `python` 指向豆包运行时 python（无 pyserial / esptool），跑 `tools\*.py` 建议显式用系统 Python。
- 上位机：`D:\DWGC\host\DWGC_Host\build\DWGC_Host.exe` 存在（12-22 11:07，361,640 B）。
- 工具脚本：`tools\udp_recv.py`、`key_test.bat/.ps1`、`run_m12_m13_rtt.bat/.ps1`、`m8_step_capture.py/.ps1`、`m8_step_analyze.py` 均在。
- Wi-Fi：本机当前连 `CQUST-M-3331`（信号 96%），**未连 `DWGC-AP`**；按既有约定，真机测试需要连 `DWGC-AP` 时由你手动连接确认，我不自动切网络。
- 人工器材：提示词要求但程序无法替代的项——充电宝（V-3）、USB 电压电流表（R-3/V-3）、240 fps 手机（V-1/V-7 备选）、A/B/C 按键与推杆动作（V-1/V-4/V-6/V-7/R-2）、胶带（按住 A 键防待机、C 键贴胶带）、以及待机/深睡测试时的人手配合——均需人工执行。

---

## 五、证据清单（本轮实际产出/改动的文件，绝对路径）

**本轮改动（仅工具与文档，未动固件、未 commit）**

- `D:\DWGC\tools\rtt_stats.py`（v1.1：验收判据对齐方案书 + 收紧目标另起行）
- `D:\DWGC\docs\代码变更记录.md`（§6 追加日志新增 2026-12-22 晚条目；文首"最后更新"补 rtt_stats v1.1）
- `D:\DWGC\docs\验收规格台账.md`（M12 行 70、M13 行 71 标注"脚本判据已对齐方案书"及回放结果）

**本轮新证据**

- `D:\DWGC\_audit\v0957_precheck.txt`（固件版本/解耦标记搜索/门控行号/工具链/板卡/串口/Wi-Fi 原始输出）
- `D:\DWGC\_audit\v1.1_rtt_stats_replay.txt`（改后脚本对 1545 / 1601 / 1611 / 1555 四份历史日志的完整回放输出）
- `D:\DWGC\TRAE-DOUBAO\HID解耦验证执行报告_20261222.md`（本报告）

**输入文档（只读）**

- `D:\DWGC\TRAE-DOUBAO\豆包执行提示词_HID解耦实机验证.md`
- `D:\DWGC\TRAE-DOUBAO\HID解耦验证单_v0.9.57.md`
- `D:\DWGC\TRAE-DOUBAO\HID解耦影响核对与重测清单.md`

**被查源码与历史证据（只读）**

- `D:\DWGC\firmware\DWGC_Joystick\DWGC_Joystick.ino`（:3167、:3236-3268）
- `D:\DWGC\firmware\DWGC_Joystick\config.h`（:216-217）
- `D:\DWGC\firmware\releases\v0.9.56\source\DWGC_Joystick\`（与工作区源码 SHA256 全同）
- `D:\DWGC\_t\serial_1m_rtt_20261212_1545.log`、`_1601.log`、`_1611.log`、`_1555.log`（仅用于脚本回放，非本轮实测）

---

## 六、未执行项与原因

| 未执行项 | 原因 | 解除条件 |
|---|---|---|
| V-0 编译 / 烧录 v0.9.57 | 源码无解耦改动（仍 v0.9.56）；红线 §8.3 禁止未经确认改固件逻辑 | 用户确认是否由我实现 v0.9.57（见 B-1 方案 A/B） |
| V-1 HID 刷新率 | 前置 V-0；且本机无 USBPcap（`tshark -D` 无 USB 接口） | V-0 完成；装 USBPcap 或同意降级为 240 fps 慢动作定性 |
| V-2 `hz` 行对比 | 前置 V-0；COM16 被 sscom 占用 | V-0 完成；用户关闭 sscom 释放 COM16 |
| V-3 仅供电不接主机 | 前置 V-0；需人工接充电宝/电流表并推杆 | V-0 完成；人工器材与动作到位；建议固件含 `tud_ready()` 判断后再测 |
| V-4 断链 HID 跟手 / UDP 归零 | 前置 V-0；需人工推杆、开 `joy.cpl`、连/断 `DWGC-AP`；当前 Wi-Fi 连的是 `CQUST-M-3331` | V-0 完成；用户手动连 `DWGC-AP` 并配合推杆/录屏 |
| V-5 模式矩阵 | 前置 V-0；需 USBPcap 抓 HID | V-0 完成；USBPcap 可用（或同意降级） |
| V-6 待机 / 深睡 | 前置 V-0；需人工不碰杆等 30 s、按 A 唤醒、看枚举 | V-0 完成；人手配合 |
| V-7 M11 按键时延 | 前置 V-0；固件无 `# hkey=` 埋点，A 组需 240 fps 慢动作（或经确认后加埋点）；需人工按键 60 次 | V-0 完成；确定 A 组方法并有人手配合 |
| R-1 M2 上报帧率 | 前置 V-0；电脑未连 `DWGC-AP` | V-0 完成；用户连 `DWGC-AP`、放行 UDP 4210 |
| R-2 M12/M13 回归 | §1 阻塞已解除；仍卡前置 V-0（本轮无新日志；只做了历史日志回放） | V-0 完成；1 m 桌面、10 min、C 键贴胶带 |
| R-3 M30 功耗 | 前置 V-0；需 USB 电压电流表人工读数 | V-0 完成；人工器材到位 |
| R-4 M8 群延迟 | 前置 V-0；需串口 `x` 与 COM 口独占 | V-0 完成；用户关闭 sscom 释放 COM16 |
| git commit / push | 红线 §8.2：不 push、不提交，验证通过后由负责人决定 | 用户决定 |

---

## 附：请负责人裁定 / 确认的 4 件事

1. **v0.9.57 固件改动谁来落**：确认是否授权我按方案 A 实现解耦（仅改 `config.h` + `DWGC_Joystick.ino` 的 HID 发送定时与取样本，不动协议/描述符/`pins.h`），还是你提供已改好的源码/bin（方案 B）。若由我改，请一并说明是否要加 `# hkey=` HID 侧埋点。
2. **M12/M13 口径冲突**：方案书口径回放 1611 轮 max=45.0960 ms（超 45 门槛 0.096 ms）、M13 峰峰 33.40/41.07/44.08 ms（3/3 超 30 门槛）；提示词"按方案书三轮全过"不成立。是否维持原判（M12 2/3、M13 峰峰未达）并在报告里如实写，还是另有裁定口径。
3. **USBPcap 是否安装**（装 D 盘需管理员权限），或同意 V-1/V-5 降级为 `joy.cpl` + 240 fps 慢动作。
4. **实机开测前的人工准备**：关闭 sscom 释放 COM16；按提示词备齐充电宝、电压电流表、手机、胶带；测试时手动连 `DWGC-AP`。确认后从 V-0 → V-2 → V-3 → V-1 → V-4 → V-5 → V-6 → V-7 → R-1/R-3/R-4 → R-2 顺序执行。