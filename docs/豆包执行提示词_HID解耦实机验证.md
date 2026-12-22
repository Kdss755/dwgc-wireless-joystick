# 豆包执行提示词 · HID 解耦实机验证

**使用说明**：把下面分隔线之后的全部内容整段复制粘贴给豆包（不要只贴片段，提示词自包含）。若豆包能操作你这台 Windows 机器，它就会自己跑命令、只在需要动手时喊人；若它只是纯对话模型，把"执行"理解成给你逐步指令即可。

---

# 任务：执行 HID 解耦后的 ESP32-S3 实机验证，并交回可追溯的判定表

你是一名测试测量工程师，负责在一台 Windows 机器 + 一块 ESP32-S3 实机上执行下面的验证。你的产出不是"建议"，而是**带原始证据的判定表**：每一项给出 通过 / 失败 / 阻塞，并指回具体文件。不允许编造任何实测数值；拿不到就写 BLOCKED 并说明卡在哪一步。

## 0 项目背景（先读懂这 30 行，后面全靠它）

这是一台 ESP32-S3 单主控的无线体感游戏摇杆样机：

- 6 路 ADC1 以 200 Hz（5 ms）采样，经"3 点滑动平均 + 一阶低通"（组合群延迟约 6.4 ms）、圆形死区、两段折线映射后输出。
- 两条输出：**原生 USB HID 手柄**（8 bit 轴，Windows 免驱，VID 303A / PID 1001）与 **Wi-Fi UDP 4210**（16 B 定长报文，magic 0xA5 数据帧 / 0xA6 心跳，上位机回 2 B ack 0xA7）。
- 上位机是 Qt 程序 `DWGC_Host.exe`（回 ack）；另有 `tools/udp_recv.py`（也回 ack）与 `tools/key_test.bat`（按键时延采集）。

**本次改动（正在验证的对象）**：把 HID 发送从"跟随 UDP 遥测节拍"改成**独立定时**。

| 改动点 | 具体内容 |
|---|---|
| 节拍 | `HID_PERIOD_US = 5000`，即 5 ms / 200 Hz，独立相位累加（不随 UDP 发送周期变化） |
| 取样本 | 用 `copyLatestSample()` 取最近一帧已写入样本，**不推进 UDP 的读指针 `g_rd`**（UDP 侧仍自己消费环形缓冲） |
| 发送判据 | 仍是"轴值/按键有变化立即发 + 静止每 100 ms 心跳补发一帧"（`HID_HEARTBEAT_MS=100`），没有改成定频全速 |
| 未变 | guard 未变（`HID_ENABLE`、`g_outMode != OUT_UDP`、`g_outMode != OUT_HID` 管 UDP/CSV）；16 B 报文格式、magic、心跳、ack 协议、`pins.h` 引脚表全部未变 |

**改前行为（对照基线）**：HID 写在 UDP 发送判据内部，有客户端时 100 Hz、**无客户端时降到 10 Hz**；因此无客户端时按键时延被拖到 50—97 ms。本次改动就是要消除这个耦合。已知基线数据见 §4。

## 1 阻塞项：先修脚本，再跑 M12/M13（不修就不准跑）

`tools/rtt_stats.py` 第 84—86 行把 M12/M13 判据硬编码成一个过时的收紧值，与方案书、台账三方不一致：

```python
# tools/rtt_stats.py:84-86 现状
    print("  M12  P50≤15  P95≤22  max≤35 : %s"
          % ("达标" if (p50 <= 15 and p95 <= 22 and mx <= 35) else "未达标"))
    print("  M13  σ≤4  峰峰≤20          : %s"
          % ("达标" if (sd <= 4 and pp <= 20) else "未达标"))
```

| 口径来源 | M12 P50/P95/max | M13 σ/峰峰 |
|---|---|---|
| 方案书表1（**验收判据以此为准**） | ≤15 / **≤28** / **≤45** ms | **≤8** / **≤30** ms |
| `rtt_stats.py:84-86` | ≤15 / 22 / 35 | 4 / 20 |
| `docs/验收规格台账.md:70-71` | ≤15 / 25 / 35 | 4 / 20（已改 P99≤20 口径） |

现有 1 m 实测 P95 = 5.5—6.8 ms、max = 33.65 / 42.09 / 45.10 ms：按方案书三轮全过，按脚本只有 1/3 轮过。

**你要做的**：把 84—86 行改成 `p50<=15 and p95<=28 and mx<=45`、`sd<=8 and pp<=30`；原来的 22/35/4/20 保留，**另起一行**打印为"收紧目标（不参与验收判定）"。改完在 `docs/代码变更记录.md` 追加一条记录。**这件事没做完之前，不要执行 §6 的 R-2，也不要给出任何 M12/M13 结论。**

## 2 环境与编译（V-0）

### 2.1 器材

- 板子 ESP32-S3 N8R2，**两个 Type-C 都要接**：板载 USB-UART 口 → 电脑（烧录 + 串口日志）；原生 OTG 口 → 电脑（HID 目标）或充电宝（仅供电场景）。
- 5 V/2.4 A 适配器；≥10000 mAh 充电宝（V-3 用）；USB 电压电流表（R-3 用）。
- 2.4 GHz 自备路由器或热点，固定信道 11；电脑防火墙放行 UDP 4210 入站。
- 胶带（按住 A 键抑制待机，除 V-6 外全程贴）；240 fps 手机（V-1/V-7 备选）。
- 软件：arduino-cli + `esp32:esp32@3.3.10`、esptool、Python 3.13、Wireshark 4.x（含 USBPcap/Npcap）、PowerShell。

### 2.2 编译与烧录

```bat
arduino-cli compile --fqbn esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=cdc,FlashSize=8M,EraseFlash=none ^
  --build-path D:\DWGC\firmware\releases\_build_v0957 D:\DWGC\firmware\DWGC_Joystick

esptool --chip esp32s3 -p COM15 -b 921600 --before no-reset --after watchdog-reset ^
  write-flash 0x10000 D:\DWGC\firmware\releases\_build_v0957\DWGC_Joystick.ino.bin
```

FQBN 写法硬约束（写错直接 `invalid value`）：

- `USBMode=default`（不是 `tinyusb`）；`CDCOnBoot=cdc`（不是 `Enabled`）；`FlashSize=8M`。
- PSRAM：README 现行命令里**没有** PSRAM 选项，以现行为准、不要临时加，否则与既有版本不构成可比序列。若你的环境编译/启动明确报 PSRAM 相关错误，才追加 `PSRAM=enabled`，并在记录里**单独注明"本批带 PSRAM 选项，不与历史产物混比"**。
- 纯 AP 口径无需额外开关：`config.h` 里 `ONENET_ENABLE` 默认就是 0。要显式声明就加 `--build-property "build.extra_flags=-DONENET_ENABLE=0"`，并用串口 `i` 行的 `mqtt=0` 复核。
- 新版本构建目录必须从上一版复制 `includes.cache`、`libraries.cache`、`core/`、`libraries/` 后再编，空目录首次库探测约 25 分钟或直接挂死。
- 烧录：固件跑 TinyUSB 时直接对复合设备的 CDC 口烧会 `Failed to connect`，要么走板载 USB-UART 的 COM 口，要么按住 BOOT 进下载模式；`--after watchdog-reset` 可直接进应用。

**要记录**：编译命令原文、arduino-cli 与 core 版本、Flash/RAM 占用与百分比、bin 大小、SHA256（`certutil -hashfile <bin> SHA256`）、CRC32（`python -c "import zlib;print(zlib.crc32(open(r'<bin>','rb').read()))"`）、串口 `i` 行的 `fw_ver` / `boot#` / `ip` / `clients` / `mqtt`。

**判据**：0 error；`i` 行 `mqtt=0` 且 `fw_ver` 为新版；设备管理器出现 `HID-compliant game controller`（VID 303A:PID 1001）与一个 COM 口；`joy.cpl` 可打开并能看到五轴与按键响应。

**证据**：`_audit/build_v0957.log`、`_audit/v0957_meta.txt`。

### 2.3 日志怎么读

**只能用板载 USB-UART 的 COM 口读日志**（115200）。原生 OTG 口在 TinyUSB 下不拉 DTR，一个字符都不出。每秒一行统计：

```
# hz=<n> dt_us min=<..> avg=<..> max=<..> cost=<..> drop=<..> tx=<..> key_n=<..> key_avg_us=<..> key_max_us=<..> key_last_us=<..> bat=<x.xx>V low=<0|1> drift=<0|1> link=<0|1> ack=<..> rtt_us min=<..> avg=<..> max=<..> n=<..> stall=<..> stallmax_ms=<..>
```

关键字段：`dt_us` 采样周期与抖动、`cost` 单次采齐六路耗时、`drop` 环形缓冲丢样本、`tx` 本秒发出的 UDP 帧数（这是上报帧率的唯一合法口径）、`stall/stallmax_ms` 的 `endPacket()` 阻塞、`link` 断链标志、`ack` ack 计数。

## 3 三个工况（V-1 至 V-5 都要分别跑）

| 代号 | 定义 |
|---|---|
| **C1 BOTH-有客户端** | 串口 `m` 切到 BOTH；电脑连 `DWGC-AP`；跑 `DWGC_Host.exe`（回 ack，`tx=100`） |
| **C2 BOTH-无客户端** | BOTH；电脑**不连** AP（或 `netsh wlan disconnect` 断开） |
| **C3 HID-only** | 串口 `m` 切到 HID only（回显 `HID only (game controller)`）；不连 AP |

串口 `m` 循环切换 BOTH → HID → UDP。切模式后固件会清 `g_ackSeen`，切回 BOTH 后要等一次 ack 再判断链状态。

## 4 基线数据（判定用，不必再翻历史）

| 量 | 改前值 |
|---|---|
| 采样抖动 `dt_us` | 最好 −46/+49 µs、次 −239/+276、最差 −808/+806 µs（即 4222—5778 µs）；`avg` 5000 |
| `tx`（C1 / C2） | 100 / 10 |
| `drop` / `stall` | 0 / 0 |
| 上报帧率 | 100.15 fps |
| `cost` | 892—907 µs |
| 按键时延（UDP，C1） | 70 次：平均 6.94 / P50 4.89 / P95 9.64 / max 10.11 ms |
| 按键时延（**C2，改前缺陷**） | 72 次：平均 53 / max 97.1 ms |
| M12 | P50 2.09 / P95 5.48—6.83 / max 33.65・42.09・45.10 ms |
| M13 | σ 2.28・2.07・1.13；峰峰 33.40・41.07；P99 11.72・11.71・11.46 ms |
| 功耗 | 5.14 V × 0.15 A = 0.771 W |
| 待机 / 唤醒 | 30 s 进待机；待机唤醒上界 250 ms；深睡唤醒 845/825/837 ms |
| 断线回中 | 212 ms、1.00—1.20 帧 |

## 5 验证项 V-1 至 V-7

> 通用要求：每项三工况各测一遍（除特别说明）；需要人手动作的步骤，先打印【请人工执行：……】并等待确认，**不要假设动作已完成**；每项至少留三件套 —— 原始件（串口文本 / pcapng / USBPcap 字段导出）、判据脚本输出、截图或录屏。

### V-1 HID 刷新率观测（核心项）

**目的**：证明 HID 报告由 5 ms 独立节拍驱动，与客户端是否在线无关。

**步骤**
1. 确认 Wireshark 捕获接口里有 `USBPcap1`，板子在该 hub 上。
2. 每个工况抓 60 s，**分两段**：前 30 s 摇杆完全不动（测心跳），后 30 s 匀速来回推左摇杆（测节拍）：
   ```bat
   tshark -i \\.\USBPcap1 -a duration:60 -Y "usb.idVendor==0x303a && usb.idProduct==0x1001 && usb.transfer_type==0x01 && usb.endpoint_address.direction==1" -T fields -e frame.time_epoch > D:\DWGC\_t\20261223-V1-<工况>-ts.txt
   ```
3. 算间隔：
   ```bat
   python -c "ts=[float(l) for l in open(r'D:\DWGC\_t\20261223-V1-<工况>-ts.txt') if l.strip()];d=sorted((b-a)*1000 for a,b in zip(ts,ts[1:]));n=len(d);print('n=%d P50=%.2f P95=%.2f max=%.2f'%(n,d[n//2],d[int(n*0.95)],d[-1]))"
   ```
   按 `ts[0]+30` 切成前后两段各算一次。
   （若没有 USBPcap：退化为 240 fps 手机慢动作拍"推杆 + `joy.cpl` 轴值变化"，只做定性判断，并在报告里标注方法降级。）

**要记录**：三工况 × 两段的 `n`、P50、P95、max；`joy.cpl` 轴值是否随杆变化。

**判据**
- 静止段：间隔 **100 ms ±10 ms**，60 s 约 600 条；**不得出现 ≤6 ms 的连续报告**（出现即"变化判据"失效）。
- 推杆段：P50 **≤5.5 ms**、P95 **≤6.5 ms**、max **≤12 ms**，平均 ≥150 帧/s。
- **跨工况：推杆段 P95 三者互差 ≤1 ms**。这是解耦生效的直接证据（改前 C2 是 100 ms 量级）；若 C2 仍 ~100 ms → 解耦未生效，判失败。

**证据**：`_t/20261223-V1-{C1|C2|C3}-ts.txt` + 同名 `.summary.txt`。

### V-2 `hz` 行 dt / drop / tx 与基线对比

**步骤**：串口 115200（板载 COM 口）；`q` 关 CSV（与 M11 同口径）；三工况各记 60 s 的 `# hz=` 行，原样落盘。

**要记录**：每秒一行的 `dt_us min/avg/max`、`drop`、`tx`、`cost`、`stall`、`stallmax_ms`、`link`、`ack`。

**判据**

| 工况 | `tx` | `dt_us` | `drop` |
|---|---|---|---|
| C1 | **100 ±1** | `avg` 5000±20；`min ≥4500`、`max ≤5500` | 0 |
| C2 | **10 ±1**（保活口径不得被改回 100） | 同上，且不劣于改前：`min ≥4200`、`max ≤5810` | 0 |
| C3 | **0**（HID-only 不发 UDP） | 同上 | 0 |

另：`cost` ≤950 µs；`stall` = 0；`stallmax_ms` >20 记异常。**C2 的 `tx` 若变成 100 → 判失败**（说明 UDP 的空口保护被顺手改掉了）。

**证据**：`_t/20261223-V2-{C1|C2|C3}.log`（必须留原始文本，不能只留统计）。

### V-3 仅供电不接主机（最可能先出问题的工况之一）

**目的**：HID 从"无客户端 10 Hz"变成"200 Hz 写一个没有 USB 主机的端点"，要证明它不阻塞主循环、不触发复位、不影响采样。

**步骤**
1. 原生 OTG 口接**充电宝**（只供电，无 USB 主机）；板载 USB-UART 口接电脑取日志。
2. 上电，`s` 关待机，`q` 关 CSV，静置 60 s。
3. 用 PowerShell 确认设备**不存在**；其间推杆 30 s：
   ```powershell
   Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match 'VID_303A&PID_1001' } | Format-List FriendlyName,Status,InstanceId
   ```
4. 串 USB 电压电流表读电流。

**要记录**：`boot#`（全程应为 1）、60 s 的 `# hz=` 行数、`dt_us min/max`、`drop`、`stall`、电流、`Get-PnpDevice` 输出、有无 USB 写失败或复位日志。

**判据**：`boot#` 恒 1（0 复位）；`# hz=` 行数 59—61（不丢秒）；`drop`=0、`stall`=0；`dt_us avg` 5000±50 µs；`dt_us max` ≤ 同工况改前基线 2 倍；推杆 30 s 与静置段的 `dt_us max` 差 ≤10%。

**失败典型**：出现 >20 ms 的秒、`# hz=` 断秒、`boot#` 增长 → `Gamepad.send()` 在无主机时阻塞。

**证据**：`_t/20261223-V3-powersupply-only.log`、`_t/20261223-V3-pnp-absent.txt`、电流读数抄录。

### V-4 断链时 HID 仍跟手，而同帧 UDP 归零（关键回归点）

**目的**：证明断线回中只作用于 UDP（`rx…rt`），HID 仍取滤波原值（`s.x…s.trig`）。无客户端 3 s 后 `g_linkLost=1`，若 HID 误用回中值，手柄会恒零，比改前更糟。

**V-4a ack 超时路径（能同时看 UDP 载荷）**
1. C1 下开 `DWGC_Host.exe` 10 s（确认 `ack=` 在涨）。
2. 关掉上位机，**电脑保持连着 AP**（否则走 V-4b 分支）。
3. 立刻抓包（tshark 不回 ack，正好用来读载荷；抓包期间不要开上位机，否则链路会恢复）：
   ```bat
   tshark -D
   tshark -i "WLAN" -f "udp port 4210" -a duration:40 -w D:\DWGC\_t\20261223-V4a-linklost.pcapng
   ```
4. 持续匀速推左摇杆到 +1500 附近并微调 30 s，同时看 `joy.cpl`；串口应出现 `# link: lost (ack timeout), axes centered`。

**V-4b 无客户端路径**
1. `netsh wlan disconnect`，等 ≥3 s（`LINK_LOST_MS=3000` 兜底）。
2. 串口出现 `# link: lost (no client), axes centered`；推杆，`joy.cpl` 必须仍随动。

**V-4c 恢复**：重连 AP + 重开上位机，串口应出现 `# link: back (...), resumed`。

**要记录**：两条 `# link:` 行的时间戳；断链期间 UDP 各帧的 `seq` 与五轴值（从 pcapng 读）；断链期间 HID 轴值变化；`joy.cpl` 录屏；恢复时刻与首帧非零的时间差。

**判据**
- UDP：断链后五轴**全 0**，且 `seq` **继续递增**（不停发、不丢帧）。
- HID：断链期间**仍随杆变化**，8 bit 值方向正确（±127 内），报告间隔 P95 ≤6.5 ms。
- 归零时延：`# link: lost` 之后**第 1 帧**即归零，≤10 ms（1 帧）。
- 恢复：≤1 帧回到非零，轴值与手位一致。
- 日志里 `lost` 与 `back` 必须成对，无反复抖动。

**失败典型**：断链后 `joy.cpl` 五轴恒 0 → HID 用了回中值，**必须回退**。

**证据**：`_t/20261223-V4a-linklost.pcapng`、`_t/20261223-V4b-nocli.log`、`_t/20261223-V4-joycpl.mp4`。

### V-5 OUT_UDP / OUT_HID 模式矩阵（关键回归点）

**步骤**：串口连按 `m`，依次 BOTH → HID → UDP；每模式观察 30 s，同时开 USBPcap 抓 HID、`udp_recv.py` 收 UDP、看串口是否出 CSV 行。

**判据（必须逐格一致）**

| 模式 | HID 报告 | UDP 数据帧 | 心跳 0xA6 | CSV 行 | `tx` |
|---|---|---|---|---|---|
| BOTH | 有（推杆 ≤6.5 ms / 静止 100 ms） | 有 | 有（100 ms） | 有（C1 约 50 Hz） | 100 或 10 |
| HID-only | 有（≤6.5 ms） | **无** | **无** | **无** | **0** |
| OUT_UDP | **无**（30 s 内 HID IN 端点 0 条新报告） | 有 | 有 | 有 | 100 或 10 |

附加：HID-only 下 `joy.cpl` 仍能完整识别并响应；**OUT_UDP 下 HID 端点必须 0 条**（漏 guard 的典型现象）。

**证据**：`_t/20261223-V5-mode-matrix.txt`（三模式计数表）+ 三个 usbpcap 文件。

### V-6 待机与深睡

**步骤**
1. 待机：不按 `s`，摇杆不动等 30 s → 串口出现 `# idle: standby`；**期间手不要碰杆**，保持 60 s 并用 USBPcap 看 HID 报告；随后推一下左摇杆，记"推到 HID 恢复变化"的时间。
2. 深睡：串口发 `o`，3 s 内用 `Get-PnpDevice` 确认设备消失；按 A 键唤醒，等枚举恢复后发 `v` 回读五路 raw 与睡前对比。

**要记录**：`# idle: standby` 时刻、待机段 HID 报告条数与间隔、唤醒时刻与首条 HID 报告时刻、`Get-PnpDevice` 前后输出、`v` 五路 raw、深睡电流（可测则记）。

**判据**
- 待机段：HID 间隔 100 ms ±10 ms（心跳），**不出现 ≤6 ms 连续报告**，报告率 ≤12 帧/s；UDP `tx` = 0。
- 待机唤醒：推杆/按键后 **≤250 ms** 恢复"变化即发"。
- 深睡：3 s 内 USB 枚举消失（无 HID 报告），`boot#` 不增。
- 深睡唤醒：枚举恢复 ≤1 s 内 `joy.cpl` 可响应；复位→首帧 ≈837 ms（±100）属**已知限制，不算失败**；`v` 五路 raw 与睡前一致。

**证据**：`_t/20261223-V6-standby.log`、`_t/20261223-V6-standby-hid.txt`、`_t/20261223-V6-deep.log`、`_t/20261223-V6-pnp-before-after.txt`。

### V-7 M11 按键时延（双通道）

**步骤**

| 组 | 工况 | 做法 |
|---|---|---|
| A | C3（HID-only，无客户端） | 推杆不动，A/B/C 各按 10 次（按 0.2 s、松 0.2 s）。若固件已有 HID 侧埋点 `# hkey=`（与 UDP 侧 `g_keyPend` 同构）直接读明细；否则用 240 fps 慢动作同时拍手指与 `joy.cpl` 按钮亮起，按帧号×4.17 ms 换算 |
| B | C1（BOTH + 有客户端） | `tools\key_test.bat`（自带 `tx≥50` 自检，低于 50 会退 2），A/B/C 各 10 次 |

**要记录**：A 组 `# hkey=` 明细（或视频帧号换算）；B 组 `key_n` / `key_avg_us` / `key_max_us` 与逐次 `# key=` 行；两组都记 `tx`。

**判据**
- HID 通道（含 20 ms 去抖）：**≤30 ms**，P95 ≤28 ms。
- HID 通道设备侧子项（去抖后采样 → `Gamepad.send()` 返回）：**≤10 ms**，max ≤20 ms。
- UDP 通道（回归）：P95 ≤9.64 ms、max ≤20 ms，样本 ≥30 次（不劣于基线 6.94/9.64/10.11）。
- A 组必须显著优于改前的 53 ms / 97.1 ms；若仍是 50—97 ms → 解耦未作用于 HID 通道，判失败。

**注意**：去抖是 4×5 ms=20 ms，设备侧埋点**不含**这 20 ms。报"≤30 ms"时必须把去抖加回去，两列数不能混写。

**证据**：`_t/serial_m11_key_<yyyyMMdd_HHmm>.log`（B 组，脚本产出）、`_t/20261223-HIDonly-M11.csv`（A 组明细）、`_t/20261223-M11-slowmo.mp4`。

## 6 回归项

| 序 | 项 | 方法 | 判据 | 证据 |
|---|---|---|---|---|
| R-1 | 上报帧率 | `python tools\udp_recv.py D:\DWGC\_t\20261223-R1-M2.csv 4210`，10 s，C1 | 100 帧/s ±1%（基线 100.15 fps），缺号 0 | `_t/20261223-R1-M2.csv` |
| R-2 | M12/M13 | `tools\run_m12_m13_rtt.bat -Minutes 10`（1 m，C 键贴胶带） | **被 §1 阻塞**；报 P50/P95/P99/max/σ/峰峰六个数 | `_t/serial_1m_rtt_<时间>.log` |
| R-3 | 功耗 | USB 电压电流表，三工况各 2 min | ≤1.5 W（基线 0.771 W），C2 增幅 ≤10% | `_t/20261223-R3-M30.txt` |
| R-4 | 群延迟 M8 | 串口 `x` + `python tools\m8_step_capture.py COM14 D:\DWGC\_t\20261223-R4-M8.csv` + `m8_step_analyze.py` | 仍 2000 点 / 平均间隔 5.000 ms；Gd 6.39/6.34 ms 量级（±0.2） | `_t/20261223-R4-M8.csv` |

## 7 执行顺序与先兆风险

**顺序**：V-0（编译烧录）→ V-2（hz 行）→ V-3（仅供电不接主机）→ V-1（HID 刷新率）→ V-4（断链）→ V-5（模式矩阵）→ V-6（待机/深睡）→ V-7（M11）→ 回归项 R-1/R-3/R-4 →（§1 修完后）R-2。

先跑 V-2/V-3 是为了尽早暴露"跑不起来"的问题，不要把时间花在取证上却发现固件在无主机时卡死。

**最可能先出问题的两个工况**：
1. **V-3 仅供电不接主机** —— 200 Hz 往一个没有主机的 HID 端点写报告，若实现里没有先判 `tud_ready()`，可能阻塞主循环，表现为丢秒、`dt_us` 爆表或复位。
2. **V-2 的 C2（无客户端）** —— 这是改动前最安静的工况，现在要额外承担 200 Hz HID 发送，采样抖动（`dt_us`）与功耗最可能在这里先恶化。

## 8 红线（违反即停止，不要自行发挥）

1. **不改** 16 B 报文格式 / magic / 心跳 / ack 协议；**不改** HID 描述符或轴位宽（8 bit）；**不改** `pins.h` 引脚表。
2. **不 push 到远端仓库**，不提交 commit（验证通过后由负责人决定）。
3. **需要改固件逻辑（含 `.ino` / `config.h` / `joystick_core.c`）时，先停下来问**，说明"要改哪一行、为什么、预期影响哪几项指标"，得到确认才动手。允许改的只有：`tools/rtt_stats.py` 的判据阈值（§1 已授权）与证据目录里的新文件。
4. **不编数据**：任何一个数必须是命令输出或截图里的原值。拿不到就写 BLOCKED + 卡在哪一步。
5. **不擅自放宽判据**：判失败就判失败，不许把阈值改宽来"通过"。口径冲突（例如判据看起来过严）要写进报告，由负责人裁定。
6. 人手动作（推杆、按键、断电、按 A 唤醒）必须走【请人工执行：…】+ 等待确认，不许假设已完成。

## 9 三条关键回归点（跑的时候盯死）

1. **断链时 HID 必须仍用滤波原值 `s.x / s.y / s.x2 / s.y2 / s.trig`，不得被回中值清零。** 判定方法：无客户端 3 s 后推杆，`joy.cpl` 五轴必须仍有量。恒零即回退。
2. **`OUT_UDP` 模式下不得有任何 HID 输出。** 判定方法：切到 UDP 模式后抓 HID 端点 30 s，必须是 0 条新报告。
3. **仅供电不接主机若出现复位或丢秒，先判 `tud_ready()`（或等价的主机在线判断）再发，或把节拍降下来**；**不要盲目重跑**同一固件去"碰运气"——那是把阻塞问题当波动。

## 10 交回格式（必须按这个结构）

```
一、结论
   总体：全过 / 带偏差通过（偏差项：…） / 失败（回退）
   阻塞项处理：rtt_stats.py 是否已改、改动前 84-86 行原文、改后原文

二、逐项判定表（Markdown 表格，一行一项）
   | 序 | 项 | 判据 | 实测值 | 通过/失败/阻塞 | 证据文件路径 | 备注 |

三、三工况关键数字对比
   | 量 | C1 有客户端 | C2 无客户端 | C3 HID-only | 基线 |

四、失败项详情（每项写：现象、复现步骤、原始证据路径、初步归因、建议动作）

五、证据清单（所有产出文件的绝对路径，按验证项分组）

六、未执行项与原因
```

**完成的条件**：V-0 至 V-7 与 R-1/R-3/R-4 都有明确判定，R-2 按 §1 状态标"已执行"或"被阻塞"，且每条判定都能指回一个真实存在的文件路径。做到这些再交回，不要中途只报"大致正常"。
