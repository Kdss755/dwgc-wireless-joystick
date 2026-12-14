# M14 测试中「DWGC-AP 连接不稳定」定位分析

> 范围：只做定位与建议，不改代码。所有结论都标了文件路径与行号，便于复核。
> 结论分三档：**已证**（有实跑数据/日志支撑）、**高度疑似**（代码可解释、缺现场证据）、**待验证**（仅提出假设与判别方法）。

---

## 0 结论摘要

先回答一个问题：**「AP 不稳」到底是 AP 真的掉了，还是固件把链路判成断了？** 这两种现象在串口/上位机上的表现几乎一样，但根因和修法完全不同。按现有证据，排序如下：

| 排序 | 候选原因 | 置信度 | 现象特征 | 关键证据 |
|---|---|---|---|---|
| P1 | `ACK_TIMEOUT_MS=200` 使断线判定对 Wi-Fi 突发丢包过敏，轴值被强制回中 + 黄灯 + OLED `LOST` | 高（代码确定，现象待现场复现） | Windows 侧仍显示已连接，但摇杆回中约 0.2—0.8 s，LED 变黄 | `config.h:180-186`、`.ino:1400-1420` |
| P2 | 电脑端无线网卡省电 / 漫游扫描 / 「无 Internet 自动切回」——**方案书要求的「关闭省电模式」从未在脚本里落实** | 高（历史已踩过，且有间接量化证据） | 周期性 40—100 ms 停顿、成串到达、偶尔整轮掉线重连 | 方案书表2「关闭省电模式」；`tools/run_5m_loss_test.ps1` 无省电设置；`项目问题与解决记录.docx` §「手机连上无上行的独立 AP…几秒后自动切回」 |
| P3 | AP 侧用 `softAPgetStationNum()` 判客户端存活（代码自己写明该表滞后可达数分钟），配合固定单播 `HOST_IP=192.168.4.2`、`WIFI_MAX_CONN=2` | 中高 | 客户端消失后仍按 100 Hz 灌包 → `endPacket` 阻塞；换机/重连拿不到 .2 → 连着但 0 帧 | `.ino:1180-1187`、`.ino:1403-1405`、`config.h:144,155` |
| P4 | 11n 聚合/块确认在弱信号下的队头阻塞 + ch11 同频干扰，造成成串丢包（这正是 M14 未达的直接原因） | 中高 | RSSI 平稳但 seq 成串缺口（3—53 帧），单分钟最高 40% | `_t/20261211-5m-M14_run23.csv`、`config.h:143,145-153` |
| P5 | 供电/复位（20 dBm 峰值 + OLED + WS2812；历史上 12-05 复位疑云、12-09 NVS/PHY 损坏） | 中低（12-11 数据可排除，现固件无法观测） | AP 彻底消失 1—2 s 后重新出现，`boot#`/复位原因可见 | `.ino:1115-1130`；`firmware/WifiDiag/WifiDiag.ino:73-85` |
| P6 | 30 s 待机 / 900 s 自动深睡被误触发 | 中（12-11 已实际踩过三次） | 不是「连不上」，是「连上了但没有数据」，seq 完全不涨 | `config.h:110-111`、`.ino:1431-1465`、12-11 run2/3/4 |
| P7 | 200 Hz `esp_timer`（单次采样约 900 µs）与 Wi-Fi 任务同在 core 0 | 低（放大抖动，不直接断连） | `dt_us max` 抬高，M1 抖动变差 | `.ino:328-332,1102-1111` |

**先排除的两条**：① 不是 ADC2 与 Wi-Fi 冲突——6 路模拟全在 ADC1（`pins.h:11-19`）；② 不是带宽不够——100 fps×16 B ≈ 128 kbps，相对 11g 54 Mbps 有两个数量级余量。

---

## 1 M14 的正式口径（以方案书为准）

### 1.1 指标定义

《无线体感游戏摇杆系统-工程方案与指标量化书》表1：

| 编号 | 指标 | 目标 | 判定方法 | 等级 |
|---|---|---|---|---|
| M14 | 丢包率 | **≤0.5%（5 m 同房间，连续 10 min）** | **Wireshark 抓包比对序号** | **必达** |

配套测试条件（同书表5 与 §4.2 空口预算）：

- 距离 5 m、同房间、无隔墙；
- **信道固定 1/6/11 之一，关闭自动选信道**；
- **「同房间直连，关闭省电模式，固定信道」**——这句话是方案书对空口预算的硬前提，也适用于 M14；
- 时间同步：设备与 PC 同一时钟源，回环校准偏差 ≤3 ms。

> 与 README 的差异：README §7 只写「5 m 丢包未达，目标 ≤0.5%」，且把 run23 描述成「一次 60 s 黑洞」。**该描述已被 12-13 复核推翻**（`docs/验收规格台账.md:48`）：run23 是 708 次短断流、最长 0.53 s，不是一次全黑。以方案书 + 台账为准，不要引用 README 的旧说法。

### 1.2 复现方法（`docs/测试手册.md` T1，第 168—190 行）

1. 串口 `v` 确认标定还在（zero ≈ 1575/1580/1600/1560/1596）；
2. 拔 USB 换 5V/2.4A 适配器供电；
3. **压住任一摇杆或按键并用胶带固定**（防 30 s 待机，实测 `AXIS/按键` 都计入动作）；
4. 板子放 5 m 端，电脑连 `DWGC-AP` 且**必须拿到 192.168.4.2**（固件是单播，见 `tools/run_5m_loss_test.ps1:244-249`）；
5. 跑 `tools/run_5m_loss_test.bat`，10 min 自动收尾，共 3 轮。

### 1.3 测试时 AP 的真实负载与连接状态

| 项 | 状态 |
|---|---|
| 客户端数 | **1 台电脑**（`WIFI_MAX_CONN=2`，实际只用 1 个） |
| 上行（设备→PC） | 100 帧/s × 16 B + 10 心跳/s ≈ **1.76 kB/s**（M19 实测） |
| 下行（PC→设备） | 10 个 ack/s × 2 B（`ack = 0xA7,0x01`） |
| 串口 | **无**（USB 已拔，5 m 处没有日志） |
| 本地外设 | OLED 500 ms 全屏刷新（core 0 任务）、WS2812 1 Hz |
| 电脑侧 | 无 Internet、Windows 会做 NCSI/强制门户探测；省电与漫游策略**未被脚本修改** |
| 记录手段 | 只有 `netsh wlan show interfaces` 每 10 s 一条 + 收包 CSV。**没有抓空口、没有设备侧事件日志** |

这张表说明一件事：**空口负载极低，M14 的丢包不可能来自带宽**；同时也说明，一旦出问题，现有证据链不足以区分「AP 掉」和「包丢」。

---

## 2 固件 AP 实现逐项审查

### 2.1 AP 配置（`config.h:141-155`、`.ino:1136-1144`）

```cpp
WiFi.persistent(false);
WiFi.mode(WIFI_AP);
bool apOk = WiFi.softAP(WIFI_SSID, WIFI_PASS, WIFI_CHANNEL, 0, WIFI_MAX_CONN);
WiFi.setSleep(false);
applyWifiProtocol();   // WIFI_LEGACY_ONLY=0，当前不生效
udp.begin(UDP_PORT);
```

| 参数 | 当前值 | 评价 |
|---|---|---|
| SSID / PASS | `DWGC-AP` / `dwgc1234` | 密码 8 位 → Arduino 默认 WPA2-PSK。注意用户描述写的是 `DWGC_AP`，**下划线/连字符不一致会导致 Windows 拿旧配置档连不上**（历史同类问题见《项目问题与解决记录》「SSID 由 ESP32-S3_Hotspot 换成 DWGC-AP 后仍拿旧配置档」） |
| 信道 | 11（12-11 实测 ch1 有 6 个强 AP、ch6 有 11 个、ch11 只有 2 个） | 选型有数据支撑，但**只在某一时段扫过一次**，不是持续频谱结论 |
| 带宽 | **未显式设置**（`softAP()` 五参版本不传 bandwidth，按驱动默认值走） | 建议显式 `esp_wifi_set_bandwidth(WIFI_IF_AP, WIFI_BW_HT20)` 并回读，避免 11n 的 HT 行为随 core 版本漂移 |
| 最大连接数 | 2 | 测试只用 1 个；但**旧 station 条目会一直占坑**（见 2.5） |
| 认证方式 | 未显式指定（依赖密码长度推断 WPA2-PSK） | 可接受；排障时应回读 `esp_wifi_get_config()` 的 `authmode` |
| 隐藏 SSID | 0（广播） | 正常 |
| inactivity 超时 | **未设置**，用 IDF 默认值 | 关键：AP 的 station 表要等 inactivity 超时才删，`config.h:175-178` 的注释自己写了「默认可达数分钟」 |
| AP 事件回调 | **没有**（`firmware/WifiDiag/WifiDiag.ino:88-116` 有现成的 JOIN/DROP + reason 码打印，主固件没搬过来） | 这是当前**最大的观测盲区**：客户端为什么掉、是 deauth 还是自己走了，固件一个字都不打 |

### 2.2 Wi-Fi 与 6 路 ADC1 / 200 Hz `esp_timer` 的共存

- 6 路模拟全部落在 ADC1（CH0/CH1/CH3/CH4/CH5/CH6，`pins.h:11-19`），**ADC2 与 Wi-Fi 的冲突不存在**，这一条可以排除。
- 采样在 `esp_timer` 周期回调里跑（`.ino:1102-1111`，`dispatch_method = ESP_TIMER_TASK`，周期 5 ms）。
- `readMvStable()` 每次连读 3 次（`.ino:328-332`），单次采样实测约 **900 µs**（`# hz ... cost=906-910`），占 5 ms 的 **18%**。
- 按 arduino-esp32 / IDF 默认配置：**esp_timer 任务在 core 0、优先级 22；Wi-Fi 任务也在 core 0、优先级 23**；`loopTask` 在 core 1。也就是说 core 0 上是「Wi-Fi + 18% 采集中断式回调 + 5% OLED 刷屏」三者叠加。
- 影响：**不会把 AP 弄断**（Wi-Fi 优先级更高、LMAC 在中断里），但会抬高 `dt_us max`（M1 抖动的已知来源，README §7 已写明）。属于「放大抖动」项，不是断连根因。

### 2.3 电源管理与省电

- `WiFi.setSleep(false)`（`.ino:1142`、`.ino:1699`）对应 `esp_wifi_set_ps(WIFI_PS_NONE)`。该 API 的语义是 **STA 省电策略**；AP-only 场景下它对 AP 的信标/射频行为没有作用，横幅里的 `ps=%d` 取的是 Arduino 缓存的布尔值（`.ino:1165-1167`），**不能当作「AP 已关省电」的证据**。要用 `esp_wifi_get_ps()` 回读才算数。
- 真正决定 M14 丢包的是**电脑网卡的省电**，固件改不了。方案书明确要求「关闭省电模式」，但 `tools/run_5m_loss_test.ps1` 全文没有 `Set-NetAdapterPowerManagement` / `powercfg` 相关设置（grep 结果为空）。
- 深睡时进睡前把 A/B 上拉到 RTC 域（`.ino:950-973`），与 Wi-Fi 无关。

### 2.4 UDP 发送、HID、OLED 的相互影响

- 发送在 `loop()`（core 1）里，`beginPacket/write/endPacket` 串行执行；单帧耗时 >20 ms 计入 `stall/stallmax`（`.ino:1244-1273`）。这是一条很好的观测点，但**只在串口接上时才看得到**，5 m 测试时恰好没有。
- v0.9.17 起发送相位改累加（`.ino:1213-1221`），v0.9.19 起 OLED 移到 core 0 低优先级任务（`.ino:864,939-945`）。因此**12-11 的 M14 三轮数据（run21/22/23）是旧固件跑的**：当时设备实发只有 94—95 fps、OLED 还在主循环里每 500 ms 卡 25 ms。**用它们判断 v0.9.27 的 AP 行为不成立，必须重跑。**
- OLED 每 500 ms 调一次 `softAPgetStationNum()`（`.ino:915`），也是驱动调用，但频率低，可忽略。

### 2.5 看门狗与「重连」逻辑

- 固件没有注册任何 WDT 处理；`loopTask` 若被 `endPacket()` 长时间阻塞，理论上会饿死 IDLE1 触发 Task WDT。`config.h:315-318` 的注释记录过「无客户端时 `endPacket()` 可阻塞数百 ms 到数秒」，说明这条路径真实存在。
- **AP 模式没有「重连」概念**：关联由客户端发起，固件能做的只有「别把旧 station 条目留着」。`.ino:1393-1394` 的注释也这么写。
- 关键矛盾：`loop()` 用 `softAPgetStationNum()` 判「有没有人听」，据此在 100 Hz / 10 Hz 之间切换（`.ino:1183-1187`）；而同一个文件在 `.ino:1388-1390` 与 `config.h:175-178` 明确写了「station 表要等 inactivity 超时才更新，默认可达数分钟」。**用一张自己声明滞后的表去决定发送速率**，后果是：客户端掉线/漫游后，固件仍向已消失的 STA 单播 100 Hz，TX 队列积压 → `endPacket()` 阻塞 → 主循环卡顿（`drop` 上升、HID 停更），直到 300 s inactivity 超时才降速。

### 2.6 内存与 NVS

- 12-07 WifiDiag 10 min 30 s：`boot#=1`、`heap 267684→264704` 后稳定；v0.9.27 编译 RAM 95,088 B / 29%。**内存不是瓶颈**。
- Wi-Fi 配置不落盘（`persistent(false)`），从源头规避了「写 NVS 掉电 → AP 起但无信标」这条历史故障（12-09，`项目问题与解决记录` §「烧录后热点完全搜不到：NVS 中 WiFi/AP 配置损坏」）。
- 但**摇杆标定的 `saveParams()` 仍会写 flash**（`.ino:705,773`），写 flash 期间 cache 关闭、Wi-Fi 会短暂停摆。M14 测试期间不按 `c`，所以不影响；排障时若边跑边按 `c`/`m`/`+/-`，会把这种停顿算进丢包。

---

## 3 原因排序（含判别方法与代码证据）

### P1　断线判定过敏：200 ms 收不到 ack 就回中（高度疑似，首要怀疑）

- 证据：`config.h:184` `ACK_TIMEOUT_MS 200`、`config.h:186` `LINK_CHK_MS 50`；`.ino:1407-1420` 一旦 `mnow - g_lastAckMs > 200` 就 `g_linkLost=1`、轴值全部写 0（`.ino:1226-1230`），同时 `ledUpdate()` 把灯变黄（`.ino:983-986`）、OLED 打 `LNK 1 ack LOST`（`.ino:915-917`）、串口打 `# link: lost`。
- 为什么现在才明显：12-11 跑 M14 时是 300 ms 超时；**12-13 为达 M15 改成 200 ms**（`config.h:180-183` 自己写了「代价：连丢 2 个心跳就判断线，Wi-Fi 抖动可能误判闪断 —— 改后必须重测 M14 丢包率」）。5 m 链路实测存在 0.2—0.8 s 的突发断流（run23 最长静默 830 ms），**必然触发**。
- 表现：电脑没掉线、Windows 还显示已连接，但摇杆周期性地回中 0.2—0.8 s、灯变黄。用户视角就是「AP 不稳」。
- 判别：串口接上（1 m 处即可）跑 5 min，数 `# link: lost` / `# link: back` 的条数与间隔；或看 `# hz ... link=` 是否频繁在 0/1 之间跳。**若 `lost` 与 `back` 成对出现且间隔 <1 s，就是这一条。**

### P2　电脑端省电 / 漫游 / 无 Internet 自动切换（高度疑似，且违反方案书前置条件）

- 方案书 §4.2 表2 的「Wi-Fi 空口 3—5 ms」前提是「**同房间直连，关闭省电模式，固定信道**」；M14 沿用同一工况。而测试脚本只做 `netsh wlan connect`（`tools/run_5m_loss_test.ps1:218`），**没有关网卡省电、没有关漫游扫描、没有关「自动切换到更好的网络」**。
- 历史证据：
  - `项目问题与解决记录.docx` §「开热点后电脑能搜到却连不上」：手机/电脑对「无上行」的独立 AP 判「无 Internet」，几秒后自动切回移动数据/校园网，表现为「连上就掉」。
  - 12-12 记录：把网卡「漫游主动性」由 2 降到 1，P95 从 12.29 ms 降到 6.30 ms（`docs/项目状态.md:60`）——**说明网卡的扫描/漫游行为确实在影响这条链路**。
- 数据侧证据：12-11 的 1 m 对照 run16（丢包 0.11%）里，相邻包到达间隔 >40 ms 的有 544 次 / 125 s ≈ **4.4 次/秒**；5 m 的 run21（丢包 0.29%）是 3015 次 / 605 s ≈ **5 次/秒**。**1 m 与 5 m 的「成串到达」频率一样**，且这些停顿处 seq 连续、不丢包 —— 典型的接收端攒批（网卡省电/主机调度），不是空口丢包。
- 注意：`udp_recv.py` 的 `t_ms` 是线程 `recvfrom` 的时刻，本身会被主机调度带偏，所以**不能用它证明 AP 抖动**（`项目问题与解决记录` 里 16.31% 那次误判就是这个坑）。判丢包只认 seq 缺口，判抖动要用设备 `uptime_ms`。

### P3　AP 侧：station 表滞后 + 固定单播 IP + max_conn=2（中高）

- station 表滞后 → 100 Hz 灌空口 → `endPacket()` 阻塞（见 2.5）。
- 固定单播 `HOST_IP "192.168.4.2"`（`config.h:155`）：固件不认「谁给我发的 ack」，只往 .2 发。如果电脑因 DHCP 租约/第二台设备占号拿到 .3，**连接完全正常但一帧都收不到**。脚本会拦（`run_5m_loss_test.ps1:244-249`），但人眼排查时极易误判成「AP 不稳」。
- `WIFI_MAX_CONN 2` + 未设 inactive 超时：旧条目不清，第三台设备（或重连的新条目）可能被拒；`.ino:1695-1704` 的 `w` 命令只是重开热点，不会主动踢旧 station。
- 判别：串口 `i` 看 `clients=`；5 m 跑的时候用 `udp_recv.py` 的 `_hb.csv`（心跳里带 `clients`、`rail_mv`、`uptime_ms`，见 `.ino:1331-1344`）——**这份 CSV 就是「AP 到底掉没掉」的设备侧铁证**，建议每轮都留。

### P4　11n 聚合 / 信道干扰导致成串丢包（中高，这就是 M14 本身）

- 12-11 三轮：run21 0.29% / run22 1.00% / run23 6.33%，同一位置、RSSI 稳定在 −55…−57 dBm、Windows 全程显示 ch11、接收速率 54—108 Mbps 波动。
- run23 逐分钟丢包：`1.77 5.21 1.61 2.45 1.05 0.78 6.75 0.04 40.45 3.53 0.00`（%），第 9 分钟 40.45%；全轮 708 次短断流，单次 3—53 帧（中位 3 帧 ≈ 30 ms）。
- **关键反证**：整轮 605 s 里 seq 没有回绕到 0、没有重启动（否则会被算成约 57k 丢包），`wlan_5m_run23.log` 每 10 s 都拿到信道与 RSSI —— **说明这一轮 AP 没掉、设备没复位，丢的是包，不是连接。** 所以「P4」解释的是 M14 指标未达，不解释「连接不稳」。
- 11n 的 A-MPDU/块确认在弱信号下会因一个子帧失败而整批重传，形成 30—500 ms 的队头阻塞，与观测到的「成串缺口、RSSI 不动」吻合。`WIFI_LEGACY_ONLY=1`（`config.h:145-153`、`.ino:999-1005`）就是为验证这条准备的，但 12-13 为测 M15 又把它关回 0。

### P5　供电与复位（中低，但当前无法观测）

- 12-05 曾怀疑 20 dBm 起振峰值把 3V3 顶进过流保护（`.ino:1116-1121`），12-07 用 WifiDiag 连跑 10 min 30 s 推翻（`boot#` 恒 1）。M30 实测整机 0.771 W，余量充足。
- 但**主固件既不打印 `esp_reset_reason()` 也不维护 `RTC_DATA_ATTR` 启动计数**（`firmware/DWGC_Joystick` 下 grep 无命中），而 WifiDiag 两样都有（`WifiDiag.ino:42,73-85,132-136`）。一旦 AP 真的重启式消失，现在**没有任何证据能区分**「deauth」和「复位」。
- 判别：把这两行搬进主固件横幅，或在 5 m 轮次里用 `_hb.csv` 的 `uptime_ms` 看有没有归零。

### P6　待机/自动关机误触发（中，历史上真的发生过）

- `IDLE_SLEEP_MS=30000`（`config.h:110`）：30 s 无动作就停数据流，AP 还在、但一帧不发；`IDLE_POWEROFF_MS=900000`（`config.h:111`）：15 min 进深睡，AP 直接消失。
- 12-11 run2/3/4 三轮 96%「丢包」就是这个：胶带松了 → 30 s 后待机（`docs/测试手册.md:192-198` 附表）。表现为「设备不发包」，极易被当成 AP 不稳。
- 判别：串口 `# idle: standby` / `# idle: auto power off`；5 m 无串口时看 `_hb.csv` 的 `uptime_ms` 是否停涨。

### P7　`esp_timer` 200 Hz 与 Wi-Fi 同核（低）

- 18% core0 占用 + OLED 5% + Wi-Fi 任务。影响 M1 抖动（已记录），不改变 AP 关联状态。若后面要压 `dt_us max`，可考虑把采样改成绑定 core 1 的 `vTaskDelayUntil` 任务，或把 `readMvStable` 从 3 读降到 2 读（会动 M3/M7 口径，需重新标定，不建议在 M14 收口期做）。

---

## 4 可验证的排查步骤（按顺序，每步都有判据）

### S0　先分流：AP 到底掉没掉（10 分钟，不改代码）

1. 1 m 处接串口，`v` 确认标定；`s` **不要按**（保持待机逻辑默认开，但压住摇杆）。
2. 电脑连 `DWGC-AP`，`ipconfig` 确认拿到 `192.168.4.2`；`netsh wlan show interfaces` 记下 Signal/Rssi/Receive rate。
3. 跑 `tools/run_5m_loss_test.ps1`（或 `udp_recv.py` 直接收），同时：
   - 串口抓 `# link: lost/back`、`# hz ... link= stall= stallmax_ms= tx= ack=`；
   - 保留 `_hb.csv`（`clients`/`rail_mv`/`uptime_ms` 三列）。
4. 判据：
   - **`lost/back` 成对且间隔 <1 s、`clients` 始终 =1** → P1，AP 没掉，是判定过敏；
   - **`clients` 在 0/1 之间跳、Windows 显示断开** → P2/P3，客户端真的走了；
   - **`uptime_ms` 归零** → P5，复位；
   - **`uptime_ms` 停涨、`# idle` 出现** → P6，待机。

### S1　设备侧补观测（需要一次小改，建议立刻做）

- 把 `WifiDiag.ino:88-116` 的 `WIFI_EVENT` 回调搬进主固件：打印 `AP_STACONNECTED` / `AP_STADISCONNECTED` 的 **reason 码**。这是唯一能区分「客户端主动走」「四次握手超时（15/204）」「认证失败（2/202）」「AP 主动踢」的手段。
- 横幅加 `esp_reset_reason()` + `RTC_DATA_ATTR` 启动计数（照抄 `WifiDiag.ino:42,132-136`）。
- 用 `esp_wifi_get_config(WIFI_IF_AP,&conf)`、`esp_wifi_get_channel`、`esp_wifi_get_bandwidth`、`esp_wifi_get_max_tx_power` 回读真实生效值——`WifiDiag.ino:160-172` 已有现成写法，但**主固件现在只回读 `WiFi.channel()/getTxPower()/getSleep()`，这三者都不足以证明 AP 配置真的生效**。
- 把 `softAPgetStationNum()` 从「每圈 loop」降到 50 ms 一次，并让发送速率只认 ack（`mnow - g_lastAckMs`），不认 station 表。

### S2　电脑侧（方案书前置条件，必须做）

```powershell
# 1 关网卡省电（按实际接口名替换 WLAN）
Get-NetAdapterPowerManagement -Name "WLAN" |
  Set-NetAdapterPowerManagement -AllowComputerToTurnOffDevice Disabled

# 2 无线适配器→省电模式 = 最高性能（AC 与 DC 都设）
powercfg /setacvalueindex SCHEME_CURRENT 19cbb8fa-5279-450e-9fac-8a3d5fedd0c1 12bbebe6-58d6-4636-95bb-3217ef867c1a 0
powercfg /setdcvalueindex SCHEME_CURRENT 19cbb8fa-5279-450e-9fac-8a3d5fedd0c1 12bbebe6-58d6-4636-95bb-3217ef867c1a 0
powercfg /setactive SCHEME_CURRENT

# 3 网卡高级属性：Roaming Aggressiveness = 1（最低）；关闭「自动切换到更好的网络」
#    路径：设备管理器 → 网卡 → 属性 → 高级
```

- 再跑一轮，对比「>40 ms 到达间隔」的频率（1 m/5 m 都测）。若从 ~5 次/秒明显下降 → P2 成立。
- 同时记录 Windows 是否在测试中做过后台扫描：`netsh wlan show interfaces` 的 Signal 突降、`事件查看器 → 系统 → WLAN-AutoConfig` 的 disconnect 记录。

### S3　空口抓包（方案书规定的 M14 判定手段）

- PC 侧 Wireshark 过滤 `udp.port == 4210`：
  - `seq` 缺口位置、缺口长度、缺口是否与「接收速率/信道切换」相关；
  - `Statistics → I/O Graph` 看是否周期性（每 100/500/1000 ms）。
- 若能开监听模式（支持 monitor 的网卡）：抓 AP MAC `12:bd:a3:63:00:9c` 的 beacon（间隔应为 100 ms）与 deauth/disassoc 帧（`wlan.fc.type_subtype == 0x0c`）。**有 deauth 就是 P2/P3；没有 deauth 只有重传，就是 P4/P2 省电。**

### S4　对照实验（每项只改一个变量）

| 实验 | 改什么 | 预期判别 |
|---|---|---|
| E1 | 串口 `w` 重开热点观察（不改代码） | 若重开后立刻恢复 → 驱动状态问题（P5 类） |
| E2 | `ACK_TIMEOUT_MS` 临时回到 300 / `LINK_CHK_MS` 100 | 若「回中闪断」消失 → P1 确认（注意这会破坏 M15 的 212 ms，只作诊断） |
| E3 | PC 关省电 + 关漫游（S2） | 若成串停顿下降 → P2 确认 |
| E4 | `WIFI_LEGACY_ONLY=1` 重烧 | 若短断流显著减少 → P4（11n 聚合）确认 |
| E5 | 信道 6 与 11 各跑一轮（同一位置） | 若差异 >2 倍 → 同频干扰 |
| E6 | `WIFI_MAX_CONN=1` + 清旧 station | 若重连立刻稳定 → P3 |
| E7 | 5 m 处用充电宝而不是适配器 | 若消失 → P5 供电 |

---

## 5 修复建议（按优先级，含影响面与回退）

1. **观测先行（0 风险，必须做）**
   搬 `WifiDiag` 的 AP 事件回调 + 复位原因 + 启动计数进主固件；`w`/`i` 增加配置回读。影响面：只增日志，不改行为；回退：删几行打印。
2. **把「链路丢失」和「M15 指标」解耦**
   保留 200 ms/50 ms 用于 M15 测量，但增加**去抖**：连续两次 50 ms 检查都超时才置 `g_linkLost`（实测 M15 会从 212 ms 变到约 262 ms，仍 ≤300 ms，余量 38 ms）；并在串口打印每次 lost/back 的持续时长，便于统计闪断次数。
   影响面：M15 需复测一次；M17 回中仍是 1 帧。回退：改回单个条件即可。
3. **发送速率不要用 station 表判活**
   `clientAlive` 改成「`mnow - g_lastAckMs < 1500` 或 `g_ackSeen==0 时用 station 表`」，并把 `softAPgetStationNum()` 降到 50 ms 一次。这样客户端消失后 1.5 s 就降速，不再向空气灌 100 Hz，`endPacket` 阻塞与 WDT 风险同步下降。影响面：无协议改动；回退：还原 1 行。
4. **AP 参数显式化并回读**
   `esp_wifi_set_bandwidth(WIFI_IF_AP, WIFI_BW_HT20)`、`esp_wifi_set_inactive_time(WIFI_IF_AP, 30)`（把旧 station 尽快清掉）、`WIFI_MAX_CONN` 测试期设 1；横幅打印 `authmode/channel/bandwidth/max_tx_power/inactive`。影响面：只影响 AP 侧；**不改 Packet/Heartbeat，不需要六处同步**。
5. **发送目标改为「最近一次 ack 的来源 IP」**
   现在写死 `HOST_IP "192.168.4.2"`（`config.h:155`）。改为记录 `udp.remoteIP()` / `IP_EVENT_AP_STAIPASSIGNED`，找不到再退回 .2。影响面：只改发送目标，不动报文格式；回退：还原 `HOST_IP`。这能根治「连着但 0 帧」这类假故障。
6. **M14 测试流程补齐方案书前置条件**
   把 S2 的省电设置、`_hb.csv` 留存、Wireshark 抓包写进 `docs/测试手册.md` T1；并在摘要里加一行「本轮 PC 省电模式：关闭/未关」。影响面：只改文档与脚本。
7. **最后再做 11n 对照**
   `WIFI_LEGACY_ONLY=1` 跑三轮（`tools/run_m14_3rounds.ps1` 已就绪）。这是唯一能验证 P4 的 A/B，不要和 1—5 混在一起改。

---

## 6 已排除项与口径警告

- **不是 ADC2 冲突**：6 路全在 ADC1（`pins.h:11-19`）。
- **不是带宽不足**：0.128 Mbps vs 54 Mbps。
- **不是内存**：10 min 30 s heap 只掉 3 KB 后稳定。
- **12-11 的三轮数据不能代表 v0.9.27**：当时还没有 v0.9.17 的发送相位修正、也没有 v0.9.19 的 OLED 移核，设备实发只有 94—95 fps；且当时 `ACK_TIMEOUT_MS=300`。**结论必须在新固件上重测。**
- **收包时间戳不能当抖动证据**：`t_ms` 是 `recvfrom` 时刻，会含主机调度；判抖动只认心跳 `uptime_ms`，判丢包只认 `seq` 缺口（这一条 12-13 已写进台账 M18）。
- **不要引用 README §7 的「60 s 黑洞」**：已被 12-13 复核推翻，run23 是 708 次短断流（最长 0.53 s）。
- **`# ap: ... ps=0` 不等于 AP 关省电**：那是 Arduino 缓存值，取的是 STA 的省电设置。

---

## 7 证据索引

| 用途 | 文件 |
|---|---|
| M14 正式口径 | 《工程方案与指标量化书》表1（M14 行）、表5（测试条件）、§4.2 表2 |
| M14 实测与判定 | `docs/验收规格台账.md:48`、`docs/验收规格台账.md:120-122` |
| 复现步骤与红线 | `docs/测试手册.md:168-198` |
| 12-11 三轮原始数据 | `_t/20261211-5m-M14_run21/22/23.csv`、`_summary.txt`、`wlan_5m_run21/22/23.log` |
| 1 m 对照 | `_t/20261211-5m-M14_run16.csv`（0.11%） |
| 固件 AP 配置 | `firmware/DWGC_Joystick/config.h:141-155`、`DWGC_Joystick.ino:1136-1144` |
| 链路状态机 | `firmware/DWGC_Joystick/config.h:180-186`、`DWGC_Joystick.ino:1400-1425` |
| 发送/阻塞观测 | `firmware/DWGC_Joystick/DWGC_Joystick.ino:1244-1273`、`1584` |
| 心跳字段（clients/rail） | `firmware/DWGC_Joystick/DWGC_Joystick.ino:1331-1344` |
| 现成的 AP 诊断写法 | `firmware/WifiDiag/WifiDiag.ino:42,73-116,160-172` |
| 历史同类问题 | `项目问题与解决记录.docx` §「开热点后电脑能搜到却连不上」、「NVS 中 WiFi/AP 配置损坏」、「5 m 丢包 1.00%」 |
| 测试脚本缺口 | `tools/run_5m_loss_test.ps1:196-249`（无省电设置）、`:244-249`（.2 单播告警） |
