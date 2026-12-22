# HID 解耦验证单（v0.9.57 · HID_PERIOD_US = 5000）

| 项 | 内容 |
|---|---|
| 验证对象 | HID 发送与 UDP 遥测门控解耦后的固件（`HID_PERIOD_US=5000`，独立相位累加） |
| 实现前提（本单据此判定） | ①HID 独立 5 ms 节拍、相位累加；②取样本用 `copyLatestSample()`，**不推进 `g_rd`**；③发送判据仍为"有变化立即发 + 100 ms 心跳"；④guard（`OUT_UDP` / `OUT_HID` / `HID_ENABLE`）与 16 B 报文格式未变 |
| 对照基线 | 改前 v0.9.55 / v0.9.56（HID 跟随遥测节拍：有客户端 100 Hz、无客户端 10 Hz） |
| 执行环境 | Windows 10/11 + ESP32-S3 N8R2 实机 + 原生 USB 口（VID 303A / PID 1001）+ arduino-cli `esp32:esp32@3.3.10` |
| 编制 | 测试与数据分析（本单不含代码改动，仅验证与取证） |
| 执行人 / 日期 | ______ / ______ |

> 判定原则（与方案书 §1.3 一致）：凡只测一次的项，**取三次独立测试的中位值**；每一条"通过"都必须能指回本单 §3 证据列里的原始文件；指不回去就不许写"通过"。

---

## 0 阻塞项：重测前必须处理（不动它，M12/M13 结论不可用）

**`tools/rtt_stats.py` 第 84—86 行硬编码的判据与方案书不一致。**

```python
# tools/rtt_stats.py:84-86（现状）
    print("  M12  P50≤15  P95≤22  max≤35 : %s"
          % ("达标" if (p50 <= 15 and p95 <= 22 and mx <= 35) else "未达标"))
    print("  M13  σ≤4  峰峰≤20          : %s"
          % ("达标" if (sd <= 4 and pp <= 20) else "未达标"))
```

| 口径 | P50 | P95 | max | σ | 峰峰 |
|---|---|---|---|---|---|
| 方案书表1 M12/M13 | ≤15 | **≤28** | **≤45** | **≤8** | **≤30** |
| `tools/rtt_stats.py:84-86` | ≤15 | 22 | 35 | 4 | 20 |
| `docs/验收规格台账.md:70-71` | ≤15 | 25 | 35 | 4 | 20（已改 P99≤20 口径） |

**影响**：现有 1 m 实测 P95 = 5.48—6.83 ms、max = 33.65 / 42.09 / 45.10 ms。按方案书（max≤45）三轮全过；按脚本（max≤35）只有 1/3 轮过。同一份日志能判出两个相反的结论。

**处置（重测前完成，属阻塞）**
1. 把 84—86 行改为方案书口径 `p50<=15 and p95<=28 and mx<=45`、`sd<=8 and pp<=30`；
2. 原 22/35/4/20 保留，另起一行打印为"收紧目标（不参与验收判定）"；
3. 改动记入 `docs/代码变更记录.md`，并在 `docs/验收规格台账.md:70-71` 标注"脚本判据已对齐方案书"；
4. 未完成前，**R-2（M12/M13 回归）不得执行、也不得引用 `rtt_stats.py` 的输出签字**。

**不阻塞但需在本单里同时报的两个口径差**（本单已按"两个都报"设计，无需改文档即可执行）：
- M11：方案书 ≤30 ms（含 20 ms 去抖），台账/README ≤20 ms。本单 V-7 同时报"HID 通道 ≤30 ms"与"设备侧子项 ≤20 ms"。
- M1：方案书 ±0.5 ms，README 改述 ±0.8 ms。本单 V-2 两个阈值都记。

---

## 1 前置准备

### 1.1 器材与设置

| 项 | 要求 |
|---|---|
| 板子 | ESP32-S3 N8R2，**两个 Type-C 都要接**：板载 USB-UART（COM 口，取日志/烧录）+ 原生 OTG（HID 目标） |
| 供电 | 5 V/2.4 A 适配器；V-3 用充电宝（≥10000 mAh），电流可测时串 USB 电压电流表 |
| 上位机 | `DWGC_Host.exe`（回 ack）+ `tools/udp_recv.py`（回 ack）+ Wireshark/tshark（**不回 ack**，用于制造断链并看载荷） |
| 网络 | 自备路由器/热点，2.4 GHz，固定 ch11；电脑与板子同网段；防火墙放行 UDP 4210 入站 |
| 其它 | 胶带（按住 A 键抑制待机，除 V-6 外都要贴）、240 fps 手机（V-1/V-7 备选）、秒表 |

### 1.2 V-0 编译与烧录

```bat
arduino-cli compile --fqbn esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=cdc,FlashSize=8M,EraseFlash=none ^
  --build-path D:\DWGC\firmware\releases\_build_v0957 D:\DWGC\firmware\DWGC_Joystick

esptool --chip esp32s3 -p COM15 -b 921600 --before no-reset --after watchdog-reset ^
  write-flash 0x10000 D:\DWGC\firmware\releases\_build_v0957\DWGC_Joystick.ino.bin
```

- **纯 AP 口径无需额外开关**：`config.h:179-180` 已 `#define ONENET_ENABLE 0`。若团队构建脚本习惯显式声明，追加 `--build-property "build.extra_flags=-DONENET_ENABLE=0"`，并以串口 `i` 行的 `mqtt=0` 复核。
- FQBN 选项值的写法不能改（`USBMode=default`、`CDCOnBoot=cdc`，写 `tinyusb`/`Enabled` 直接 `invalid value`）；`EraseFlash=none` 与 README §4 现行命令一致，**不要临时改成 `PSRAM=enabled`**，否则与既有版本不构成可比序列。
- 新版本目录必须是从上一版复制缓存后的空目录（`includes.cache`、`libraries.cache`、`core/`、`libraries/`），否则首次库探测约 25 分钟或挂死。

**要记录**

| 数据 | 取自 |
|---|---|
| Sketch Flash / RAM 占用、百分比 | 编译输出末行 |
| bin 大小、CRC32、SHA256 | `certutil -hashfile ... SHA256`、`python -c "import zlib;print(zlib.crc32(open(r'...','rb').read()))"` |
| `fw_ver`、`boot#`、`ip`、`clients`、`mqtt=0` | 板子重启后串口 `i` 命令 |
| 编译命令原文、arduino-cli 版本、core 版本 | 抄录 |

**判据**：编译 0 error；`i` 行 `mqtt=0`、`fw_ver` 为新版；设备管理器出现 `HID-compliant game controller`（VID 303A:PID 1001）与一个 COM 口；`joy.cpl` 可打开且能看到轴/按键。

**证据**：`_audit/build_v0957.log`、`_audit/v0957_meta.txt`（含 SHA256/CRC32/占用）

### 1.3 基线对照表（改前数值，全部可追溯）

| 量 | 改前值 | 出处 |
|---|---|---|
| `dt_us` 抖动 | 最好 −46/+49 µs、次 −239/+276、最差 −808/+806 µs；`avg` 5000 | 12-13 三屏，`_t/w0_sweep_*.log` |
| `tx`（有客户端 / 无客户端） | 100 / 10 | 45 个 1 s 窗 min=max=100；无客户端 `tx=10` 符合设计 |
| `drop` / `stall` | 0 / 0 | 同上 |
| 上报帧率 | 100.15 fps（19.98 s 2001 帧） | `_t/w0_m18_run3.csv` |
| 单次采样耗时 `cost` | 892—907 µs | README §6 |
| 按键时延（UDP，`tx=100`） | 70 次 平均 6.94 / P50 4.89 / P95 9.64 / max 10.11 ms | `_t/serial_m11_key_20261212_1719.log` |
| 按键时延（**无客户端，改前缺陷**） | 72 次 平均 53 / max 97.1 ms | `_t/serial_m11_key_20261212_1730.log` |
| M12 延迟 | P50 2.09 / P95 5.48—6.83 / max 33.65 / 42.09 / 45.10 ms | `_t/serial_1m_rtt_20261212_*.log` |
| M13 抖动 | σ 2.28 / 2.07 / 1.13；峰峰 33.40 / 41.07；P99 11.72 / 11.71 / 11.46 ms | 同上 |
| 功耗 | 5.14 V × 0.15 A = 0.771 W | 12-13 USB 表 |
| 待机 / 深睡唤醒 | 30 s 进待机；待机唤醒上界 250 ms；深睡唤醒 845/825/837 ms | `_t/m28_wake_uart*.log` |
| 断线回中 | 212 ms；回中 1.00 / 1.20 帧 | `_t/w0_m17.csv`、`_t/w0_m15_run2.csv` |

---

## 2 验证项

> 每项都必须三工况（**BOTH-有客户端 / BOTH-无客户端 / HID-only**）各测一遍，除非该项另有说明。三工况定义：
> - **BOTH-有客户端**：`m` 切到 BOTH，电脑连 `DWGC-AP`，跑 `DWGC_Host.exe`（会回 ack，`tx=100`）。
> - **BOTH-无客户端**：`m` 切到 BOTH，电脑**不连** AP（或用 `netsh wlan disconnect` 断开）。
> - **HID-only**：`m` 切到 HID only（串口回显 `HID only (game controller)`），不连 AP。

### V-1 HID 刷新率观测（本单核心）

**目的**：证明 HID 报告由 5 ms 独立节拍驱动，与客户端在线状态无关。

**步骤**
1. 装 Wireshark（含 USBPcap）；`Wireshark → 捕获 → 选项` 里确认有 `USBPcap1`。用 `Get-PnpDevice` 找到板子所在 hub（一般 `USBPcap1`）。
2. 三种工况各抓 60 s，**分两段**：前 30 s 摇杆完全不动（测心跳），后 30 s 匀速来回推左摇杆（测节拍）。
   ```bat
   tshark -i \\.\USBPcap1 -a duration:60 -Y "usb.idVendor==0x303a && usb.idProduct==0x1001 && usb.transfer_type==0x01 && usb.endpoint_address.direction==1" -T fields -e frame.time_epoch > D:\DWGC\_t\20261223-V1-hidonly-ts.txt
   ```
3. 算间隔（cmd 里直接跑）：
   ```bat
   python -c "ts=[float(l) for l in open(r'D:\DWGC\_t\20261223-V1-hidonly-ts.txt') if l.strip()];d=sorted((b-a)*1000 for a,b in zip(ts,ts[1:]));n=len(d);print('n=%d P50=%.2f P95=%.2f max=%.2f'%(n,d[n//2],d[int(n*0.95)],d[-1]))"
   ```
4. 前后 30 s 分段各算一次（在 python 里按 `ts[0]+30` 切）。

**要记录**：三工况 × 两段 的 `n`、P50、P95、max；同时记 `joy.cpl` 里轴值是否随杆变化（定性）。

**判据**

| 段 | 判据 | 依据 |
|---|---|---|
| 静止段 | 报告间隔 **100 ms ±10 ms**，60 s 内约 600 条；**不得出现 ≤6 ms 的连续报告** | `HID_HEARTBEAT_MS=100`，变化判据必须仍在生效 |
| 推杆段 | P50 **≤5.5 ms**、P95 **≤6.5 ms**、max **≤12 ms**，平均 ≥150 帧/s | 5 ms 节拍 + USB 轮询 1 ms → 理论上限 6 ms |
| 跨工况 | 推杆段 P95 三工况**互差 ≤1 ms** | 这是"解耦生效"的直接证据；改前该值在无客户端时是 100 ms |
| 改前对照 | 无客户端推杆段 P95 应为 100 ms 量级 | 若仍是 100 ms → 解耦未生效，判失败 |

**证据**：`_t/20261223-V1-{both-cli|both-nocli|hidonly}-ts.txt` + 同名 `.summary.txt`

---

### V-2 `hz` 行 dt/drop/tx 与基线对比

**目的**：确认解耦没有反噬采样与 UDP 侧（UDP 仍按 100 Hz / 10 Hz 自适应）。

**步骤**
1. 串口 115200 打开（板载 COM 口；原生口在 TInyUSB 下不拉 DTR 不出字符，**别用原生口读日志**）。
2. `q` 关 CSV（减主循环占用，与 M11 测试同口径）。
3. 三工况各记 60 s 的 `# hz=` 行。

**要记录**（每秒一行，原样落盘）

| 字段 | 关注点 |
|---|---|
| `dt_us min/avg/max` | 采样周期与抖动（M1） |
| `drop` | 环形缓冲丢样本数，必须 0 |
| `tx` | 本秒发出的 UDP 帧数（M2 的唯一合法口径） |
| `cost` | 单次采齐六路耗时（µs） |
| `stall` / `stallmax_ms` | `endPacket()` 阻塞次数与最大值 |
| `link` / `ack` | 断链标志与 ack 计数 |

**判据**

| 工况 | `tx` | `dt_us` | `drop` |
|---|---|---|---|
| BOTH-有客户端 | **100 ±1**（基线 45 窗恒 100） | `avg` 5000±20；`min ≥4500`、`max ≤5500` | 0 |
| BOTH-无客户端 | **10 ±1**（保活口径**不得被顺手改回 100**） | 同上，且**不得比改前更差**：`dt_us min ≥4200`、`max ≤5810`（改前最差一屏 4222—5778 µs） | 0 |
| HID-only | **0**（`g_outMode==OUT_HID` 不发 UDP） | 同上 | 0 |

另加一条：`cost` ≤950 µs、`stall` = 0；`stallmax_ms` >20 即记异常（会出现主循环被空口钉住的假丢包）。

**证据**：`_t/20261223-V2-{both-cli|both-nocli|hidonly}.log`（原始串口文本，**不要只留统计**）

---

### V-3 仅供电不接主机（解耦新增的最坏工况）

**目的**：HID 从"无客户端 10 Hz"变成"200 Hz 写一个没有 USB 主机的端点"。要证明它不阻塞主循环、不触发复位、不影响采样。

**步骤**
1. 原生 OTG 口接**充电宝**（只供电，无 USB 主机）；板载 USB-UART 口接电脑取日志。
2. 上电，`s` 关待机（避免 30 s 后进待机干扰），`q` 关 CSV，静置 60 s。
3. 其间用 `Get-PnpDevice` 确认**不存在** VID 303A:PID 1001 设备；同时推杆 30 s。
4. 串 USB 电压电流表记电流。

**要记录**：`boot#` 计数、60 s 的 `# hz=` 行、`dt_us min/max`、`drop`、`stall`、电流、`Get-PnpDevice` 输出、是否出现 USB 写失败/复位日志。

```powershell
Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match 'VID_303A&PID_1001' } | Format-List FriendlyName,Status,InstanceId
```

**判据**
- `boot#` 全程恒为 1（0 次复位），`# hz=` 行数 59—61（不丢秒）；
- `drop` = 0、`stall` = 0、`dt_us avg` 5000±50 µs、`dt_us max` ≤ 2× 同工况改前基线；
- 无 USB 主机时 HID 写失败**不得**产生可见副作用（不得出现日志刷屏、主循环卡顿）；
- 推杆 30 s 期间 `dt_us max` 与静置段差异 ≤10%。

**失败典型**：`dt_us` 突然出现 >20 ms 的秒、`# hz=` 断秒、`boot#` 增长 —— 说明 `Gamepad.send()` 在无主机时阻塞，必须回退。

**证据**：`_t/20261223-V3-powersupply-only.log`、`_t/20261223-V3-pnp-absent.txt`、电流读数抄录

---

### V-4 断链时 HID 仍跟手，而同帧 UDP 归零

**目的**：证明断线回中只作用于 UDP（`rx…rt`），HID 仍取滤波原值（`s.x…s.trig`）——这是解耦最容易"顺手统一"搞坏的地方（无客户端时 `g_linkLost=1`，若 HID 误用 `rx`，手柄会恒零）。

**步骤（三个子场景都要做）**

**V-4a：ack 超时路径（能同时看 UDP 载荷）**
1. `m` 切 BOTH；电脑连 AP；开 `DWGC_Host.exe` 10 s，让它回 ack（`ack=` 计数增长）。
2. 关闭 `DWGC_Host.exe`，**保持电脑连着 AP**（否则走 V-4b 分支）。
3. 立刻用 tshark 抓 UDP（tshark 不回 ack，正好用来读载荷）：
   ```bat
   tshark -D
   tshark -i "WLAN" -f "udp port 4210" -a duration:40 -w D:\DWGC\_t\20261223-V4a-linklost.pcapng
   ```
   （`-D` 先查本机无线接口编号/名称，Windows 上常为 `WLAN` 或 `\Device\NPF_{GUID}`；抓包期间**不要**开上位机，否则它一回 ack 链路就恢复了，制造不出断链。）
4. 手上持续匀速推左摇杆到 +1500 附近并保持/微调 30 s，同时开 `joy.cpl` 观察。
5. 串口应出现 `# link: lost (ack timeout), axes centered`。

**V-4b：无客户端路径（不能抓包，只看串口 + joy.cpl）**
1. `netsh wlan disconnect`，等 ≥3 s（`LINK_LOST_MS` 兜底）。
2. 串口出现 `# link: lost (no client), axes centered`。
3. 推杆，`joy.cpl` 必须仍随动。

**V-4c：恢复**
1. `netsh wlan connect name=DWGC-AP` + 重开上位机。
2. 串口出现 `# link: back (...), resumed`。

**要记录**：`# link:` 两行的时间戳；断链期间 UDP 数据帧的 `seq` 与 `x/y/x2/y2/trig`（从 pcapng 读）；断链期间 HID 轴值变化；`joy.cpl` 录屏/截图；恢复时刻与首帧非零的时间差。

**判据**

| 观察点 | 通过条件 |
|---|---|
| UDP 载荷 | 断链后五轴**全为 0**，且 `seq` **继续递增**（不丢帧、不停发） |
| HID 载荷 | 断链期间**仍随杆变化**，8 bit 值方向正确（±127 内），报告间隔 ≤6.5 ms（P95） |
| 归零时延 | `# link: lost` 之后**第 1 帧**即归零，≤10 ms（1 帧，对齐 M17 口径） |
| 恢复 | 恢复后 ≤1 帧回到非零，且轴值与手位一致 |
| 反向检查 | `grep "# link" 日志` 中 lost 与 back 必须成对出现，无反复抖动 |

**失败典型**：断链后 `joy.cpl` 五轴恒 0 —— HID 用了 `rx`，**必须回退**（无客户端时手柄完全不可用，比改前更糟）。

**证据**：`_t/20261223-V4a-linklost.pcapng`、`_t/20261223-V4b-nocli.log`、`_t/20261223-V4-joycpl.mp4`

---

### V-5 OUT_UDP / OUT_HID 两种模式（guard 矩阵）

**目的**：确认解耦后三条 guard（`g_outMode != OUT_UDP` 管 HID、`g_outMode != OUT_HID` 管 UDP/心跳/CSV）都没漏。

**步骤**：串口连按 `m`，依次切 BOTH → HID → UDP（回显见 `.ino:3615-3616`），每种模式观察 30 s，同时开 USBPcap 抓 HID、`udp_recv.py` 收 UDP、串口看 CSV 是否有行。

**判据（预期矩阵）**

| 模式 | HID 报告 | UDP 数据帧 | 心跳 0xA6 | CSV 行 | `tx` |
|---|---|---|---|---|---|
| BOTH | 有（≤6.5 ms / 静止 100 ms） | 有 | 有（100 ms） | 有（有客户端 50 Hz） | 100 或 10 |
| HID-only | 有（≤6.5 ms） | **无** | **无** | **无** | **0** |
| OUT_UDP | **无**（30 s 内 HID IN 端点 0 条新报告） | 有 | 有 | 有 | 100 或 10 |

**要记录**：每模式 30 s 内的 HID 报告条数、UDP 数据帧数、心跳数、CSV 行数、串口 `hz` 行 `tx`。

**判据补充**
- HID-only 下手柄仍能被 `joy.cpl` 完整识别并响应（这条同时是"双模可切换"任务书的验收点）。
- OUT_UDP 下 **HID IN 端点必须 0 条**（漏 guard 的典型现象是仍在发）。
- 切模式后 `g_ackSeen` 会清零（`.ino:3374`），因此 HID-only 切回 BOTH 后要等一次 ack 再判 `link` 状态，避免误记断链。

**证据**：`_t/20261223-V5-mode-matrix.txt`（含三模式计数表）+ 三次 usbpcap 文件

---

### V-6 待机与深睡

**目的**：确认 5 ms 节拍不会让待机/深睡失去"停发"语义，也不会把功耗抬起来。

**步骤**
1. **待机**：不按 `s`，摇杆不动，等 30 s → 串口出现 `# idle: standby`；**期间手不要碰杆**，保持 60 s，用 USBPcap 看 HID 报告；随后推一下左摇杆，记从推到 HID 恢复变化的时间。
2. **深睡**：串口发 `o`（进深睡），3 s 内用 `Get-PnpDevice` 确认设备消失；按 A 键唤醒，等枚举恢复，发 `v` 回读五路 raw 与睡前对比。

**要记录**：`# idle: standby` 时刻、待机段 HID 报告条数与间隔、唤醒时刻与首条 HID 报告时刻、`Get-PnpDevice` 前后输出、`v` 五路 raw、深睡电流（如可测）。

**判据**

| 观察点 | 通过条件 |
|---|---|
| 待机段 HID | 间隔 100 ms ±10 ms（心跳），**不出现 ≤6 ms 连续报告**；报告率 ≤12 帧/s |
| 待机段 UDP | `tx` = 0（UDP 停发语义不变） |
| 待机唤醒 | 推杆/按键后 **≤250 ms** 内 HID 恢复"变化即发" |
| 深睡 | 3 s 内 USB 枚举消失（无 HID 报告）；`boot#` 不增 |
| 深睡唤醒 | 枚举恢复 ≤1 s 内 `joy.cpl` 可响应；复位→首帧 ≈837 ms（±100，属已知限制，不作为失败项） |
| NVS | `v` 五路 raw 与睡前一致（校准不丢） |

**证据**：`_t/20261223-V6-standby.log`、`_t/20261223-V6-standby-hid.txt`、`_t/20261223-V6-deep.log`、`_t/20261223-V6-pnp-before-after.txt`

---

### V-7 M11 按键时延（双通道）

**目的**：给出 HID 通道的按键时延，并把改前"无客户端 53/97.1 ms"的缺陷对照注销。

**步骤**

| 组 | 工况 | 做法 |
|---|---|---|
| A | HID-only（无客户端） | 推杆不动，A/B/C 各按 10 次（按 0.2 s、松 0.2 s）。若固件已有 HID 侧埋点（`# hkey=`，与 `g_keyPend` 同构），直接读明细；否则用 240 fps 手机慢动作同时拍手指与 `joy.cpl` 按钮亮起，按帧号换算 |
| B | BOTH-有客户端 | `tools\key_test.bat`（脚本自带 `tx≥50` 自检，**低于 50 直接退 2**），A/B/C 各 10 次 |

**要记录**：A 组 `# hkey=` 明细（或视频帧号×4.17 ms）、B 组 `key_n` / `key_avg_us` / `key_max_us` 与逐次 `# key=` 行；两组都要记 `tx`。

**判据**

| 项 | 通过条件 | 说明 |
|---|---|---|
| HID 通道（含去抖） | **≤30 ms**，P95 ≤28 ms | 方案书 M11 原文"含 20 ms 去抖 + 5 ms 采样" |
| HID 通道（设备侧子项） | 去抖后采样→`Gamepad.send()` 返回 **≤10 ms**，max ≤20 ms | 与现有 UDP 侧口径同构，便于和基线对比 |
| UDP 通道（回归） | P95 ≤9.64 ms、max ≤20 ms，样本 ≥30 次 | 不劣于 12-12 基线（6.94 / 9.64 / 10.11） |
| 改前对照 | A 组必须显著优于 53 ms / 97.1 ms | 若仍是 50—97 ms → 解耦未作用于 HID 通道，判失败 |

**注意**：`BTN_DEBOUNCE_N=4`×5 ms = 20 ms 去抖在采样回调里完成，设备侧埋点**不含**这 20 ms；报"≤30 ms"时必须把去抖加回去，两列数不能混写。

**证据**：`_t/serial_m11_key_<yyyyMMdd_HHmm>.log`（B 组，脚本自动产出）、`_t/20261223-HIDonly-M11.csv`（A 组明细）、`_t/20261223-M11-slowmo.mp4`

---

## 3 回归项（与本单同批做，避免二次开板）

| 序 | 项 | 方法 | 判据 | 证据 |
|---|---|---|---|---|
| R-1 | M2 上报帧率 | `python tools\udp_recv.py D:\DWGC\_t\20261223-R1-M2.csv 4210`，10 s，有客户端 | 100 帧/s ±1%（基线 100.15 fps），缺号 0 | `_t/20261223-R1-M2.csv` |
| R-2 | M12/M13 | `tools\run_m12_m13_rtt.bat -Minutes 10`（1 m，C 键贴胶带） | **被 §0 阻塞**：脚本判据改完才可执行；报 P50/P95/P99/max/σ/峰峰六个数 | `_t/serial_1m_rtt_<时间>.log` |
| R-3 | M30 功耗 | USB 电压电流表，三工况各 2 min | ≤1.5 W（基线 0.771 W），无客户端工况增幅 ≤10% | `_t/20261223-R3-M30.txt` |
| R-4 | M8 群延迟 | 串口 `x` + `python tools\m8_step_capture.py COM14 D:\DWGC\_t\20261223-R4-M8.csv` + `m8_step_analyze.py` | 仍 2000 点 / 平均间隔 5.000 ms；Gd 6.39/6.34 ms 量级（±0.2） | `_t/20261223-R4-M8.csv` |

> R-1/R-4 是"确认没被带偏"，R-3 是解耦新增工况的必测项，R-2 是唯一被阻塞项。

---

## 4 判定汇总（执行时填写）

| 序 | 项 | 判据 | 实测 | 判定 | 证据文件 | 签字 |
|---|---|---|---|---|---|---|
| V-0 | 编译/烧录 | 0 error、`mqtt=0`、HID 枚举 | | | | |
| V-1 | HID 刷新率 | 静止 100±10；推杆 P95≤6.5；跨工况差≤1 | | | | |
| V-2 | hz 行 | tx 100/10/0；dt 5 ms±0.5；drop 0 | | | | |
| V-3 | 仅供电不接主机 | 0 复位、不丢秒、dt 不劣化 | | | | |
| V-4 | 断链 HID 跟手 / UDP 归零 | HID 跟手；UDP 五轴 0；≤1 帧归零 | | | | |
| V-5 | 模式矩阵 | 三模式与预期表逐格一致 | | | | |
| V-6 | 待机 / 深睡 | 待机 ≤12 帧/s；深睡枚举消失；唤醒 ≤250 ms | | | | |
| V-7 | M11 双通道 | HID ≤30 ms；UDP 不劣于基线 | | | | |
| R-1 | M2 | 100±1 fps | | | | |
| R-2 | M12/M13 | 方案书 15/28/45 + σ8/pp30 | **阻塞** | | | |
| R-3 | M30 | ≤1.5 W | | | | |
| R-4 | M8 | Gd≈6.4 ms | | | | |

**总体判定**：______（全过 / 带偏差通过，偏差项：______ / 失败，回退）

---

## 5 证据命名与归档

- 统一格式：`_t/20261223-<验证项>-<工况>-<指标>.<ext>`，例如 `_t/20261223-V1-both-nocli-ts.txt`、`_t/20261223-V4a-linklost.pcapng`。日期取实际执行日。
- 每项至少三件套：**原始件**（串口文本 / pcapng / usbpcap 字段导出）、**判据脚本输出**（tshark/python 的一行统计）、**截图或录屏**（`joy.cpl`、设备管理器、`# hz=` 屏）。
- 首行写清：固件 bin 的 SHA256、CRC32、`fw_ver`、AP 信道、客户端数、USB 口、执行人。缺任何一项，该证据不可引用进报告。

---

## 6 失败处置与回退

| 失败项 | 处置 |
|---|---|
| V-1 HID 仍是 100 ms（无客户端） | 解耦未生效：查 HID 块是否仍在 `if (now - tLastSend >= sendPeriod)` 内 |
| V-1 静止段出现 5 ms 连续流 | `changed` 判据失效：查是否漏了轴/按键比较，或丢了 `hidSent` 首帧逻辑 |
| V-2 无客户端 `tx` 变成 100 | UDP 保活被顺手改回 100 Hz → 空口灌包风险回归，必须回退 |
| V-3 出现复位/丢秒/dt 爆表 | 无主机时 HID 写阻塞主循环 → **整批回退**，改用"先判 `tud_ready()` 再发"或降节拍 |
| V-4 断链后 HID 恒 0 | HID 误用 `rx`（回中值）→ **整批回退**，比改前更糟 |
| V-5 OUT_UDP 下仍有 HID 报告 | guard 漏 `OUT_UDP` → 回退 |
| V-6 待机仍 200 Hz 发 | 待机语义丢失 → 功耗与 M28 承诺受影响，回退或补 `g_standby` 判据 |
| V-7 HID 通道 >30 ms | 先看设备侧子项：子项超 10 ms 属实现问题；子项正常但总时延超，说明 20 ms 去抖与 5 ms 节拍叠加已到方案书边界，需按《影响核对》§4.2 甲/乙案改口径，**不得默默放宽** |

**回退口径**：任一项判失败即整批不通过，恢复到 v0.9.56 产物（`firmware/releases/` 内既有 bin 与 SHA256 可核），并在 `docs/代码变更记录.md` 记一条"解耦验证未通过 + 失败项 + 原始证据路径"。

---

## 7 风险提示

解耦把"无客户端"从原本最安静的工况变成"UDP 10 Hz + HID 200 Hz"的新最坏工况：**V-3（仅供电不接主机）与 V-2 无客户端段最可能先暴露问题**，其次是 V-6 待机功耗。建议执行顺序 V-0 → V-2 → V-3 → V-1 → V-4 → V-5 → V-6 → V-7 → 回归项，先排除"跑不起来"的风险，再取证性能指标。
