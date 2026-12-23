# DWGC v0.9.57「HID 发送与 UDP 遥测门控解耦」ESP32-S3 实机验证报告

- 日期：2026-12-23（采集与判定）
- 固件：`D:\DWGC\firmware\DWGC_Joystick\DWGC_Joystick.ino` v0.9.57（纯 AP 构建，四镜像全写 0x0/0x8000/0xe000/0x10000；启动横幅 `# DWGC joystick v0.9.57 | S3 | Fs=200 Hz Fp=100 Hz | ... | idle=1 | az=1 ...`）
- 执行依据：`D:\DWGC\TRAE-DOUBAO\豆包执行提示词_HID解耦实机验证.md`（§10 报告要求 312—332 行）
- 判定原则：按提示词原文逐项如实判，未放宽任何阈值；方法降级处均单独标注
- 设备测试后状态：mode=BOTH(0)、idle=off、csv=off、无上位机运行；COM16 正常；电脑 Wi-Fi 已断开 DWGC-AP
- 主仓：工作区在 HEAD `b9c9dec` 之上，未 commit、未 push

---

## 一、结论

**总体判定：不通过（FAIL）。** 14 项中 5 项 PASS（V-4b、V-4c、V-5、R-3、R-4）、6 项 FAIL（V-1、V-2、V-4a、V-6、V-7、R-1）、1 项原判据 BLOCKED 但替代口径 PASS（V-3）、1 项未执行（R-2）；V-0（烧录与版本确认）PASS。

| 判定 | 项目 |
|---|---|
| PASS | V-4b、V-4c、V-5（Win32 HID 直读替代）、R-3、R-4（COM16 替代 COM14） |
| 部分 PASS / 原判据 BLOCKED | V-3（原接线下无日志、无 hz/电流；替代口径通过：无阻塞、无复位、89.5 fps） |
| FAIL | V-1（方法降级为 Win32 直读）、V-2（三工况 `dt_us` 带外）、V-4a（仅 HID 报告间隔 P95 不达标）、V-6（待机段 HID 心跳三项判据）、V-7（A 组设备侧尾延迟、B 组 UDP 回归 P95）、R-1（空口/接收侧丢 7.7%） |
| 未执行 | R-2（M12/M13 10 min / 1 m 采集） |

**核心发现（一句话）**：v0.9.57 确实把 HID 发送从 `OUT_UDP` 门控中解耦出来了——UDP 断链/无客户端时 HID 仍随杆、五轴归零正确、重连 1 帧恢复、深睡掉线后按 A 键可重新枚举并唤醒、功耗 ≤0.69 W 远低于 1.5 W；但 **5 ms（200 Hz）独立 HID 节拍没有在主机侧兑现**：主机侧 HID 报告仅约 50—130 条/s（推杆时 P95 22.0/45.1/74.9 ms），V-4a、V-7-A、V-6 待机、V-1 四项直接由这一根因导致（见第四、五节归因）。

> **v0.9.58 复测修正（2026-12-23，详见 §七）**：v0.9.58 修正了 HID 发送判据（使用中每 5 ms 连续发 + 扳机/摇杆 HID 小信号死区）。USBPcap 正式方法在 **C2（BOTH 无客户端）** 下实测：静止 30 s 301 条（10.03 条/s，P50 100.00 ms，P95 100.04 ms，无 ≤6 ms 突发）；推杆保持 30.30 s 6061 条（200.0 条/s，P50 5.000 ms，P95 5.033 ms，max 5.229 ms）。据此 **V-1（C2）与 V-6 待机 HID 三项由 FAIL 修正为 PASS**；V-1 的 C1/C3 跨工况、V-2、V-4a、V-7、R-1 等未在 v0.9.58 下重测，仍维持 v0.9.57 原判定，不据此宣称总体验收通过。

### §1 阻塞项处理（`tools/rtt_stats.py` 判据口径）

- **改动前原文**（第 84—87 行硬编码收紧值，出处 `docs\代码变更记录.md` 第 1388 行）：
  - `M12 P50≤15 P95≤22 max≤35`
  - `M13 σ≤4 峰峰≤20`
  （脚本旧版 v1.0 把这些收紧值与方案书表 1 不一致的阈值直接当验收判定，同一份日志会判出相反结论。）
- **改动后原文**（`tools\rtt_stats.py` v1.1，现第 87—97 行附近）：
  ```
  # v1.1（2026-12-22）：验收判据改为方案书表1 口径（M12 15/28/45，M13 σ8/峰峰30）；
  # 原脚本硬编码的 22/35/4/20 属于收紧目标，保留另起一行打印，不参与验收判定。
  print("  M12  P50≤15  P95≤28  max≤45 : %s   [验收判据·方案书表1]" ...)
  print("  M13  σ≤8  峰峰≤30          : %s   [验收判据·方案书表1]" ...)
  ```
- **回放验证**（`_audit\v1.1_rtt_stats_replay.txt`，对 12-12 三轮 1 m 日志）：1545 2.09 / 5.48 / 33.6465（σ 2.28、峰峰 33.40）→ M12 达标；1601 2.09 / 5.11 / 42.0950（σ 2.07、峰峰 41.07）→ M12 达标；1611 2.08 / 6.82 / **45.0960**（超 ≤45 门槛 0.096 ms）→ M12 未达；M13 峰峰 33.40 / 41.07 / 44.08 **3/3 超 ≤30 未达**。仅改判据输出，不改统计口径。
- **与 R-2 的关系**：§1 的脚本阻塞已解除；R-2 未执行不是被 §1 卡住，而是本轮机测进入后半程后空口出现 8—17% 丢包与 ack 超时抖动（R-1 FAIL），M12/M13 的 RTT 样本会被空口丢包污染，未再安排 10 min 静置窗口。此项记为「未执行」，不算通过也不算阻塞。

---

## 二、逐项判定表（按执行顺序）

| 项 | 工况 / 方法 | 关键实测 | 判据 | 判定 | 证据 |
|---|---|---|---|---|---|
| V-0 | v0.9.57 烧录 + 启动横幅 | 四镜像写完，横幅 v0.9.57；COM16 115200 收日志 | 版本正确、日志通路可用 | **PASS** | `20261223-V0957-boot-banner.log`、`_audit\v0957_upload_full.log` |
| V-2 | C1 BOTH+host / C2 BOTH 无客户端 / C3 HID-only 无客户端，各 63 s 窗口 | C1 tx 100（99—103）/ avg 4997—5003 µs / min 3735（25 窗 <4500）/ max 6278（21 窗 >5500）；C2 tx 10（9—11）/ avg 4999—5000 / min 4189（1 窗 <4200，差 11）/ max 5877（1 窗 >5810，超 67）；C3 tx 0 / avg 4999—5000 / min 4196（4 窗 <4500）/ max 5870（4 窗 >5500）；三工况 drop=0、cost=910、stall=0、link 正常 | tx 与工况对应（100/10/0）、dt avg 5000±100、C2 min≥4200 max≤5810、C3/C1 带内、drop=0、无 stall | **FAIL**（三工况均出现带外窗口；C1 最重） | `20261223-V2-C1.log`、`-C2.log`、`-C3.log` |
| V-4a | C1：BOTH+host，杀上位机 40+ s（tshark 抓 WLAN 4210 不回 ack，不重连），run4 为正式件 | UDP：最后非零 seq 34242 @kill+214 ms → 34243 起连续 3054 帧五轴全 0（30.45 s、100.0 fps、seq 恒 +1）；串口 `# link: lost (ack timeout), axes centered` @kill+313.6 ms；重开 host 后首帧非零 seq 37297 早于串口 back 行 70 ms（ack 到达即恢复），串口 `# link: back (ack), resumed` @重启+1668 ms，back 后首帧 +5.6 ms (-1417,1411,0,0,7) 与手位一致；lost/back 窗口内各 1 条成对。HID（Win32 直读）：断链段 3348 条，x −127..+115、非零 3331、与上条不同 3345/3347；间隔 p50 8.99 / **p95 20.02** / max 103.02 ms，≤6.5 ms 占 37.2%；最快甩杆窗 90.0 条/s、p95 19.99 ms。主机侧总速率约 90—130 条/s（峰在 5/10 ms） | UDP 断链后五轴全 0 且 seq 递增：PASS；HID 断链期间仍随杆、方向正确：PASS；**HID 报告间隔 P95≤6.5 ms：FAIL（20.02 ms）**；归零 ≤10 ms（9.8 ms、1 帧）：PASS；恢复 ≤1 帧回非零且轴值一致：PASS；lost/back 成对：PASS（恢复后尾段另有一次 40.6 ms 零值短抖动 + 一对 lost/back，已如实记） | **FAIL**（6 项中仅 HID 间隔不达标） | `20261223-V4a-linklost.pcapng`、`-serial.log`、`-hid.txt`、`-meta.txt`、`20261223-V4a-summary.txt` |
| V-4b | C2：无客户端路径（先 BOTH、断开 AP），推杆约 10 s | `# link: lost (no client), axes centered` @断开 >3 s；lost 段 20.52 s、tx=10、link=1；lost 期间 HID 1351 条/65.8 条/s，x −127 保持、松手回 0、未卡死未用回中值；重连 `# link: back (station), resumed`，tx 回 77→100、link=0；lost/back 各 1 条成对 | 出现 no client 分支、断开 ≥3 s 触发、lost 期间 tx=10/link=1、HID 仍随杆、重连回 station 且 tx 回 100、lost/back 成对 | **PASS** | `20261223-V4b-raw.log`（=`-nocli.log`）、`-hid.txt`、`-meta.txt`、`20261223-V4b-summary.txt` |
| V-4c | 恢复（ack 与 station 两条路径） | ack：V-4a run4 back 后首帧 +5.6 ms、seq 37298=(-1417,1411,0,0,7)；station：V-4b back 后 tx 77→100、link 0 | 恢复后 ≤1 帧回非零、轴值一致 | **PASS** | 同 V-4a / V-4b |
| V-6 | 待机段 + 唤醒 + 深睡 | 待机（60.6 s）：tx 自 st2+1.66 s 起恒 0（PASS）；HID 1975 条 = 32.58 条/s，dt P50 19.95 / P95 103.99 / min 2.91 / max 107.3 ms，≤6 ms 间隔占 14.4%，**最长连续 ≤6 ms 报告 8 个（st2+42.89..42.94 s）**，90—110 ms 仅 10.1%（判据 60 s 约 600 条、P50≈100 ms、P95≈100 ms、无连续 ≤6 ms 报告 → 三项均不达标）；唯一变动轴是 **rx(扳机) ∈ −9..0**（−1 出现 1064 次、0 884 次），x/y/z/rz/ry 恒 0、hat/btn 0 → changed 反复触发。唤醒：wake2 首个 `|x|>20` 报告 @6340.620 → `# idle: resumed (x=-2000 y=20 trig=-4 btn=0)` 串口 @6340.983 = +363 ms（含 USB CDC 约 140 ms 滞后 → 设备侧约 223 ms ≤250 ms，边界 PASS）；推杆时 HID 间隔 4—5 ms 恢复变化即发。深睡：`o` 回显 `# manual power off (deep sleep)`，串口 o+43 ms 断开，PnP 首次查无 @o+3.436 s（Get-PnpDevice 单次 0.8—2.9 s，仅轮询上界）；按 A 键后 HID open click+1 ms、首帧 click+5.5 ms（`0305fb05fbf7...`）、串口 click+9 ms 打开、click+0.17 s 见 hz tx=10 link=0、click+0.44 s `# link: lost (no client), axes centered`、click+1.17 s link=1、t_pnp_present=pop+60.12 s（早于 click 0.10 s，即唤醒后重新枚举）；`v` 对比：raw 差 +12/+14/+14/+14/+15 mV（≈0.9%，基本一致）；zero 由 1699/1703/1712/1676/1787 变为 base 1763/1772/1788/1754/1787（adj 归 0，重启复位），trig cal 不变。**`boot#` 固件启动横幅无此字段，未取得** | 待机 tx=0：PASS；待机 HID 三项：FAIL；唤醒 ≤250 ms：PASS（边界）；深睡 PnP 消失、按 A 唤醒重枚举、raw 标定保持：PASS（boot# 未验证） | **FAIL** | `20261223-V6-summary.txt`、`-standby.log`/`-standby-hid.txt`/`-standby-meta.txt`、`-deep.log`/`-deep-hid.txt`/`-deep-meta.txt`、`20261223-V6-pnp-before-after.txt`；旁证 `-standby-attempt1*` |
| V-7 | A 组：HID-only、无客户端、keylog=on（`20261223-HIDonly-M11.csv`）；B 组：C1 BOTH+host，`tools\key_test.ps1 -Port COM16 -Sec 90` | A：64 条 `# hkey=`（btn=1 12、2 10、4 12、0 30；人工多按，如实记）。设备侧 n=64：min 2.15 / P50 5.16 / P95 9.18 / **max 38.05** / mean 6.18 ms（>10 ms 4 次、>20 ms 1 次；离群 38.05 ms 在 t=1798006823.827，紧邻 823.791 的 `# hz=` 行，疑串口打印阻塞未证实）；含 20 ms 去抖：min 22.15 / P50 25.16 / P95 29.18 / max 58.05 ms；tx 全 0。B：94 窗、60 事件（按下 30 + 松开 30；A10 / B9 / C11），avg 6.74 / P50 6.75 / **P95 11.71** / max 12.99 ms；>20 ms 为 0；tx 分布 {100:83, 101:7, 99:1, 102:1, 98:1, 103:1}；UDP 回归 max≤20 PASS、样本≥30 PASS、**P95≤9.64 FAIL**。异常旁证：由 UDP 切回 BOTH 瞬间 hz 出现 `key_n=1 key_avg_us=50004537`（~50 s 陈旧 g_keyPend）与 `dt_us max=40183` | A 组设备侧 max≤20（严格 FAIL：38.05）、含去抖 P95≤28（29.18 FAIL）；B 组 key 时延 P95≤9.64（11.71 FAIL） | **FAIL** | `20261223-HIDonly-M11.csv`、`20261223-V7-summary.txt`、`serial_m11_key_20261223_1422.log`、`20261223-V7-B-keytest-console.txt` |
| R-1 | C1 口径：BOTH、电脑连 DWGC-AP、`udp_recv.py ... 4210 --sec 12` 回 ack；串口同步记录 | 直接绑 4210 与上位机冲突后改用 udp_recv；清 ARP 残留后 ping 通（RTT 60—192 ms，信号 96% / −34 dBm / ch11）。12 s：udp_recv 1082 帧 / 12.2 s = **88.7 fps**，丢 7.7%，缺号 79，心跳 106（丢约 13%），ack 间隔 avg 110.8 ms；设备侧 hz `tx=100 drop=0 dt_us min≈3.8—4.7 / avg≈4999—5000 / max≈5.2—6.2 ms`；串口同窗反复 `# link: lost (ack timeout)` / `back`。前两次 10 s 为 65.9 / 84.3 / 84.2 fps | 100 fps ±1%、缺号 0 | **FAIL**（空口/接收侧丢包，非设备发送不足） | `20261223-R1-M2.csv`、`-M2_hb.csv`、`-M2-try2/try3*`、`20261223-R1-serial.log`、`20261223-R1-summary.txt` |
| R-2 | M12/M13 1 min / 10 min 采集 | 未执行（见 §1） | — | **未执行** | — |
| R-3 | 原生 USB 串电压电流表，三段各 2 min，idle=off、csv=off | C1 tx≈100 用户抄表 5.28 V / 0.12—0.13 A = 0.634—0.686 W；C2 tx=10 5.30 V / 0.12 A = 0.636 W；C3 tx=0 5.30 V / 0.12 A = 0.636 W；drop 均 0 | 每工况 ≤1.5 W；C2 相对 C1 增幅 ≤10% | **PASS**（均低于基线 0.771 W；C2/C1 增幅在表分辨率 0.01 A≈0.053 W 噪声内） | `20261223-R3-C1/C2/C3-serial.log`、`20261223-R3-M30.txt` |
| V-5 | Win32 HID 直读替代 USBPcap（USBPcap 未安装）；csv 保持 on，测三模式吞吐，各段约 66—69 s | BOTH：HID 3507 条(~52/s)；UDP 3201 帧/32 s、0 丢 + hb 317；CSV 3437 行(~51 Hz)；hz tx {100:58,101:5,99:3,102:3}。HID-only：HID 3322 条(~50/s)；UDP 0/0；CSV 0；tx 全 0。OUT_UDP：HID 0 条/66 s（阻塞 ReadFile 无数据；切回 BOTH 后立即收到、阻塞线程才返回）；UDP 3201/317；CSV 3286；tx {100:61,101:3,98:1,102:1}。测后恢复 BOTH、q 关 csv | 三模式 HID/UDP/CSV 互斥与带宽并存关系符合预期 | **PASS（方法降级：USBPcap 抓包未做、joy.cpl 目视未做）** | `20261223-V5-{BOTH|HIDonly|UDP}-{serial.log,hid.txt,udp.csv,udp_hb.csv,udp-console.txt}`、`20261223-V5-mode-matrix.txt` |
| R-4 | `m8_step_capture.py COM16`（COM14 不可用，改 COM16）→ `m8_step_analyze.py` | 2001 行（2000 数据点），span 9995.0 ms，平均间隔 **5.000 ms**；raw 1650→2650 mV，阶跃 @2004.78 ms，settled 1.0；fit tau 4.83 ms，t63.2% 5.89 / t90% 9.89 / t95% 12.99 ms；design Gd_total **6.41 ms**（MA3+EMA tau 3.3、α 0.7802：Gd_MA 5.00 + Gd_EMA 1.41） | 2000 点、5.000 ms 间隔；Gd 6.39±0.2 ms 量级 | **PASS**（COM 口替代 COM14） | `20261223-R4-M8.csv`、`20261223-R4-M8-summary.txt` |
| V-3 | 仅供电不接主机（用户确认两 USB 口不能同时插）。原口径只插 CH343(COM14)：OLED 亮、AP 可见，COM14 在 115200/9600/921600/230400/74880/57600 下发 `i` 均 0 字节（固件 CDCOnBoot=cdc，Serial=原生 USB CDC，UART0 无日志）。替代口径：原生 USB 悬空（无主机），CH343 供电，PC Wi-Fi 连 DWGC-AP，udp_recv 78 s（静置 20 s + 约 30 s 推杆 + 收尾） | 数据 6975 帧 / 77.9 s = 89.5 fps；hb 694 平均 101.9 ms；clients=1、mode 0、rail 3223—3253；**hb uptime_ms 177960→257027 严格单调（+79.1 s）→ 0 复位**；seq 7775→15689，16 处跳号（max 202）无回退；静置窗仅 20 s（无法发 `s` 关 idle） | 原判据：hz/dt_us/drop/stall/boot#/电流 + 0 复位；替代口径：不断流 0 复位 | **原判据 BLOCKED / 替代口径 PASS（无阻塞、无复位）** | `20261223-V3-pnp-absent.txt`、`-powersupply-only.log`（仅表头）、`-M2.csv`、`-M2_hb.csv`、`-recv-console.txt`、`20261223-V3-summary.txt` |

---

## 三、三工况关键数字对比

> 工况：**C1** = BOTH + 上位机（有 ack）；**C2** = BOTH 无客户端；**C3** = HID-only 无客户端。

| 指标 | C1 BOTH+host | C2 BOTH 无客户端 | C3 HID-only 无客户端 | 改前 / 基线 / 判据 |
|---|---|---|---|---|
| V-2 hz `tx`（帧/s，各窗口众数） | 100（99—103） | 10（9—11） | 0 | 预期 100 / 10 / 0 |
| V-2 `dt_us avg`（µs） | 4997—5003 | 4999—5000 | 4999—5000 | 5000±100 |
| V-2 `dt_us min`（µs） | **3735**（25 窗 <4500） | **4189**（1 窗 <4200，差 11） | **4196**（4 窗 <4500） | C2 判据 ≥4200 |
| V-2 `dt_us max`（µs） | **6278**（21 窗 >5500） | **5877**（1 窗 >5810） | **5870**（4 窗 >5500） | C2 判据 ≤5810 |
| V-2 `drop` / `cost` / `stall` | 0 / 910 / 0 | 0 / 910 / 0 | 0 / 910 / 0 | drop=0、无 stall |
| V-1 静止 30 s 报告率（条/s） | **56.5** | 9.7 | 9.5 | 目标 ≈10/s（100±10 ms） |
| V-1 静止 P50 / P95（ms） | 12.02 / 49.95 | 100.07 / 116.97 | 104.97 / 108.05 | P50≈100、P95≈100 |
| V-1 静止 ≤6 ms 连续报告 | 有（最长 7 个） | 无 | 无 | 无 |
| V-1 推杆报告率（条/s） | **110.1** | **63.4** | **72.9** | ≥150（200 Hz 的 75%） |
| V-1 推杆 P50 / P95 / max（ms） | 7.00 / **21.99** / 107.03 | 7.03 / **45.06** / 348.00 | 6.99 / **74.88** / 279.95 | ≤5.5 / ≤6.5 / ≤12 |
| V-1 跨工况 P95 互差（ms） | — | 23.1（C1↔C2） | 52.9（C1↔C3） | ≤1 |
| R-3 整机功耗（W） | 0.634—0.686 | 0.636 | 0.636 | ≤1.5；改前基线 0.771 |
| R-1 接收帧率（fps） | 88.7（丢 7.7%） | — | — | 100±1%、缺号 0 |
| V-7 按键时延 P50 / P95 / max（ms） | B 组 6.75 / **11.71** / 12.99 | — | A 组去抖 25.16 / **29.18** / 58.05（无去抖 max **38.05**） | 改前 P50 53 / 97.1；判据见 §二 |

**V-5 三模式吞吐（另表，非 C1—C3 口径）**

| 模式 | HID 条/s | UDP 帧/秒（32 s） | CSV 行/s | hz tx |
|---|---|---|---|---|
| BOTH | 3507 条 / ~69 s ≈ 52/s | 3201 帧、0 丢 + hb 317 | 3437 行 ≈ 51 Hz | {100:58,101:5,99:3,102:3} |
| HID-only | 3322 条 / ~67 s ≈ 50/s | 0 / 0 | 0 | 全 0 |
| OUT_UDP | 0 条 / 66 s（ReadFile 阻塞） | 3201 帧、0 丢 + hb 317 | 3286 行 | {100:61,101:3,98:1,102:1} |

---

## 四、失败项详情

### 1. V-1 HID 刷新率（FAIL，方法降级：Win32 HID 直读时间戳）

- **复现**：每工况先静置 30 s，再弹窗提示推左摇杆 30 s；用 Win32 `CreateFile(\\?\hid#vid_303a&pid_1001&mi_00#...)` + `ReadFile` 读 12 B 报告并记 `time.time()`。USBPcap 未装（`D:\Tools` 有安装包，驱动需管理员安装并重启 Windows，未获批准），无 240 fps 慢动作设备。
- **观察**：
  - C1：静止 30 s 1694 条（56.5/s），P50 12.02 / P95 49.95 / max 104.01 ms，≤6 ms 占 17.2%、最长连续 ≤6 ms 7 个；推杆 29.5 s 3248 条（110.1/s），P50 7.00 / P95 21.99 / max 107.03 ms。
  - C2：静止 30 s 292 条（9.7/s），P50 100.07 / P95 116.97 / max 131.03 ms，无 ≤6 ms 连续报告；推杆窗 45.7 s（pop+217..262 s）2898 条（63.4/s），P50 7.03 / P95 45.06 / max 348.00 ms，≤6 ms 占 37.5%、最长连续 ≤6 ms 25 个。
  - C3：静止 30 s 285 条（9.5/s），P50 104.97 / P95 108.05 / max 130.01 ms，无 ≤6 ms 连续报告；推杆 29.5 s 2152 条（72.9/s），P50 6.99 / P95 74.88 / max 279.95 ms，≤6 ms 占 42.5%、最长连续 ≤6 ms 47 个。
  - 附注：C3 期间 hz 显示 bat=5.19/5.16 V（异常于 3.25 V，未深究）。
- **判定**：三工况推杆 P95 均远超 6.5 ms，报告率 110/63/73 条/s <150，跨工况 P95 互差 23—53 ms ≫1 ms → FAIL。
- **归因**：Win32 时间戳含 PC 调度与 USB 轮询影响，但「静止段 C1 连续出现 ≤6 ms 报告」「推杆段只有 63—110 条/s」是发送侧行为的直接体现；与 V-4a（90—130 条/s，峰在 5/10 ms）、V-7-A（hkey P50 5.16 ms 但 max 38 ms）一致。**疑似 HID 发送块受主循环周期/串口打印/USB 端点节奏限制，5 ms 独立节拍未真正形成 200 Hz 流**（未定论）。

### 2. V-2 hz 行（FAIL）

- **观察**：C1 63 窗中 25 窗 `dt_us min<4500`、21 窗 `max>5500`（min 最低 3735、max 最高 6278 µs）；C2 1 窗 min=4189 µs（低于 4200 差 11）、1 窗 max=5877 µs（高 67）；C3 4 窗 min<4500、4 窗 max>5500；三工况 `tx` 与 `drop=0` 正常、avg 均在 5000±100 内、无 stall。
- **判定**：即使按最宽的 C2 阈值也不达标（C2 两处单窗越界；C1/C3 按 C1 宽阈值 4500/5500 亦多处越界）→ FAIL。
- **归因**：与 V-1 同源，5 ms 节拍的抖动在 1 s 窗口内表现为 min/max 越界；C1 最重，可能是 hz 串口打印与 HID 发送/遥测同在主循环相互抢占，或软件定时相位漂移，未证实。
- **建议**：优先在固件用 `micros()` 相位累加 + 独立检查（不改报文/描述符），定位 loop 内耗时块；复测 V-2 一次即可。

### 3. V-4a HID 报告间隔 P95（FAIL，仅此一项）

- 断链期间 HID 仍随杆（x −127..+115、3345/3347 与上条不同）、归零 1 帧/9.8 ms、恢复 +5.6 ms 均 PASS；唯一不达标：主机侧报告间隔 P95=20.02 ms（判据 ≤6.5 ms），最快甩杆窗 90.0 条/s、p95 19.99 ms、≤6.5 ms 占 37.2%。与 V-1 同一根因。
- 备注：恢复后 +52.3 s 尾段出现一次 40.6 ms 零值短抖动（5 帧）+ 一对 lost/back（间隔 215 ms），如实记录，非断链窗口内。

### 4. V-6 待机段 HID 心跳（FAIL；其余子项 PASS）

- 待机 60.6 s：tx 自 st2+1.66 s 起恒 0 → PASS。HID 1975 条/60.6 s=32.58 条/s，P50 19.95 / P95 103.99 / max 107.3 ms，≤6 ms 占 14.4%，最长连续 ≤6 ms 报告 8 个（st2+42.89..42.94 s），90—110 ms 仅 10.1% → 三条判据均 FAIL。
- **根因证据**：唯一变动轴为 `rx(扳机) ∈ −9..0`（−1 出现 1064 次、0 884 次），x/y/z/rz/ry 恒 0、hat/btn 0；`changed` 判定不看死区（设计如此，HID 侧为保实时性），扳机 ±1 LSB 噪声使 changed 反复成立 → 变化即发、破坏 100 ms 心跳。
- 唤醒：+363 ms（含 USB CDC 约 140 ms 滞后 → 设备侧约 223 ms ≤250 ms，边界 PASS）；深睡：PnP 首次查无 @o+3.436 s（轮询上界）、按 A 唤醒后 HID 首帧 click+5.5 ms、重枚举、raw 差 ≤15 mV、zero 复位为 base、trig cal 保留 → PASS；`boot#` 因固件启动横幅无此字段未验证。
- **建议（需负责人裁定是否改固件）**：HID `changed` 判定对扳机轴加阈值/死区（如 |Δrx|≥2 或阈值滤波），或仅在 x/y 变化时走「变化即发」；同时约束待机时扳机进入死区。
- 异常记录：首次深睡未计时，用户按 A 后 USB 未恢复，重插线恢复（无复现于后续正式轮）。

### 5. V-7 按键时延（FAIL）

- **A 组（HID-only、无客户端、keylog=on）**：64 条 `# hkey=` 设备侧 min 2.15 / P50 5.16 / P95 9.18 / **max 38.05** / mean 6.18 ms；`>10 ms` 4 次、`>20 ms` 1 次（离群 38.05 ms 在 t=1798006823.827，紧邻 823.791 的 `# hz=` 行，疑串口打印阻塞，未证实）；含 20 ms 去抖 P95 29.18 ms / max 58.05 ms。严格判据（设备侧 max≤20、含去抖 P95≤28）→ FAIL；但 P50 25.16 ms（含去抖）显著优于改前的 53 / 97.1 ms。tx 全 0 正常。
- **B 组（C1 BOTH+host，tx=100）**：94 窗、60 事件（按下 30 + 松开 30；A10 / B9 / C11），avg 6.74 / P50 6.75 / **P95 11.71** / max 12.99 ms（>20 ms 为 0）；UDP 回归 P95≤9.64 → FAIL，max≤20 PASS，样本≥30 PASS。
- **异常旁证**：由 UDP 切回 BOTH 瞬间 hz 出现 `key_n=1 key_avg_us=50004537`（约 50 s 陈旧 g_keyPend）与 `dt_us max=40183`，提示模式切换时 g_keyPend 未清理。

### 6. R-1 上报帧率 M2（FAIL）

- 现象：12 s 窗口 `udp_recv` 1082 帧/12.2 s = 88.7 fps，丢 7.7%，缺号 79，心跳丢约 13%、ack 间隔 avg 110.8 ms；设备侧 `tx=100 drop=0`，dt_us avg≈5000，说明设备发送节拍正常，丢失在空口/PC 接收侧。串口同窗反复 `# link: lost (ack timeout), axes centered` / `# link: back (ack), resumed`；此前测的 ping RTT 60—192 ms（本地 AP 异常偏高，信号 96%、ch11），两轮试跑 84.2—84.3 fps、丢 10—13%。
- 前置：设备深睡重启后 PC 旧 ARP 残留（192.168.4.1 Incomplete），`Remove-NetNeighbor -InterfaceAlias 'WLAN 2' -AddressFamily IPv4` 后恢复连通。直接绑 4210 与 DWGC_Host 冲突，改用 udp_recv 回 ack。
- **归因（未定论）**：空口 2.4G 干扰/AP 与 PC 侧接收（WLAN 省电/信道）导致丢包与 ack 超时抖动，非固件 tx 不足；不能排除固件在丢包重传/链路状态切换上的放大效应。
- **建议**：重连 AP、清 ARP、关闭网卡省电或换信道后复测 1 min；若接收仍 <99 fps 再查空口抓包（WLAN 侧 tshark）与固件 send 时序。

### 7. V-3 原判据 BLOCKED 说明（非 FAIL）

- 用户确认「板子两个 USB 口不能同时插（否则没电）」，且固件 `CDCOnBoot=cdc` 使 Serial=原生 USB CDC，UART0（CH343/COM14）无日志 → 原口径（只插 CH343 + 读 COM14 hz/电流）不可执行，记为 BLOCKED。
- 替代口径（原生 USB 悬空无主机，CH343 供电，PC Wi-Fi 连 AP，udp_recv 78 s）：6975 帧/77.9 s=89.5 fps，hb 694 平均 101.9 ms，`uptime_ms` 177960→257027 严格单调（+79.1 s）→ **0 复位**，seq 16 处跳号但无回退，12 s 后每秒 95—105 fps，仅 64.6 s 处一次 0.75 s 空口空白；静置窗仅 20 s（无法串口发 `s` 关 idle）。
- 未取得：原判据的 hz/dt_us/drop/stall/“boot#”/整机电流。

---

## 五、证据清单（绝对路径）

**汇总文件（本轮新写/已有）**
- `D:\DWGC\_t\20261223-V1-summary.txt`
- `D:\DWGC\_t\20261223-V2-C1.log`、`-C2.log`、`-C3.log`（无单独汇总，统计已重算入本报告）
- `D:\DWGC\_t\20261223-V3-summary.txt`
- `D:\DWGC\_t\20261223-V4a-summary.txt`、`D:\DWGC\_t\20261223-V4b-summary.txt`
- `D:\DWGC\_t\20261223-V5-mode-matrix.txt`
- `D:\DWGC\_t\20261223-V6-summary.txt`
- `D:\DWGC\_t\20261223-V7-summary.txt`
- `D:\DWGC\_t\20261223-R1-summary.txt`
- `D:\DWGC\_t\20261223-R3-M30.txt`
- `D:\DWGC\_t\20261223-R4-M8-summary.txt`

**原始数据**
- V-0：`D:\DWGC\_t\20261223-V0957-boot-banner.log`、`D:\DWGC\_audit\v0957_upload_full.log`
- V-1：`D:\DWGC\_t\20261223-V1-C1-ts.txt` / `-C1-meta.txt`、`-C2-ts.txt` / `-C2-meta.txt`、`-C3-ts.txt` / `-C3-meta.txt`
- V-2：`D:\DWGC\_t\20261223-V2-C1.log`、`-C2.log`、`-C3.log`
- V-3：`D:\DWGC\_t\20261223-V3-pnp-absent.txt`、`-powersupply-only.log`、`-M2.csv`、`-M2_hb.csv`、`-recv-console.txt`
- V-4：`D:\DWGC\_t\20261223-V4a-linklost.pcapng`、`-serial.log`、`-hid.txt`、`-meta.txt`（run1—run3 旁证）；`D:\DWGC\_t\20261223-V4b-raw.log`（=`-nocli.log`）、`-hid.txt`、`-meta.txt`；attempt1 旁证
- V-5：`D:\DWGC\_t\20261223-V5-{BOTH|HIDonly|UDP}-{serial.log,hid.txt,udp.csv,udp_hb.csv,udp-console.txt}`
- V-6：`D:\DWGC\_t\20261223-V6-standby.log`/`-hid.txt`/`-meta.txt`、`-deep.log`/`-hid.txt`/`-meta.txt`、`20261223-V6-pnp-before-after.txt`；旁证 `-standby-attempt1*`
- V-7：`D:\DWGC\_t\20261223-HIDonly-M11.csv`、`serial_m11_key_20261223_1422.log`、`20261223-V7-B-keytest-console.txt`
- R-1：`D:\DWGC\_t\20261223-R1-M2.csv`、`-M2_hb.csv`、`-M2-try2.csv`/`-try2_hb.csv`、`-try3.csv`/`-try3_hb.csv`、`20261223-R1-serial.log`
- R-3：`D:\DWGC\_t\20261223-R3-C1-serial.log`、`-C2-serial.log`、`-C3-serial.log`
- R-4：`D:\DWGC\_t\20261223-R4-M8.csv`

**§1 判据修改与归档**
- `D:\DWGC\tools\rtt_stats.py`（v1.1，第 87—97 行）
- `D:\DWGC\docs\代码变更记录.md`（第 1388 行记录改前第 84—87 行原文与回放结论）
- `D:\DWGC\docs\验收规格台账.md`（第 70—71 行 M12/M13 口径）
- `D:\DWGC\_audit\v1.1_rtt_stats_replay.txt`
- `D:\DWGC\TRAE-DOUBAO\HID解耦验证执行报告_20261222.md`

**说明**：分析脚本位于 `%TEMP%`（`v2_final_an.py`、`v6_wake2*.py`、`v7_a_an.py`、`v_r1*_v57.py`、`v3_an.py`、`v1_an.py` 等），可重跑；未改动固件、报文、描述符、引脚。

---

## 六、未执行项与原因

| 未执行项 | 原因 | 影响 |
|---|---|---|
| V-1 的 USBPcap 正式抓包方法 | USBPcap 驱动未安装（`D:\Tools\usbpcap_setup\USBPcapSetup-1.5.4.0.exe` 等），安装需管理员 + 重启 Windows，未获批准 | V-1 以 Win32 HID 直读时间戳降级判定，结论仍按原文判 FAIL；若需 100% 排除 PC 侧调度影响需装驱动后复测 |
| V-1 的 240 fps 慢动作替代 | 无慢动作拍摄设备/条件 | 同上 |
| V-4 / V-5 / V-6 的 joy.cpl 目视或录屏 | 无录屏/采集环境，且本轮以 HID 原始报告为证 | 不影响逐项数字判定，但缺人眼确认的旁证 |
| V-3 原接线口径（只插 CH343/COM14 读日志、hz/dt_us/drop/stall、boot#、整机电流） | 两 USB 口不能同时插；`CDCOnBoot=cdc` 时 UART0 无日志；改用供电+Wi-Fi 替代口径 | 原判据 BLOCKED；替代口径验证 0 复位/无阻塞 |
| V-6 `boot#` 计数校验 | v0.9.57 启动横幅无 `boot#` 字段（已读横幅原文确认） | 深睡唤醒复位判定只能靠 PnP 枚举 + zero 复位回 base + HID 首帧；`boot#` 项未验证 |
| V-6 深睡电流、V-3 整机电流 | 需断开 USB 串口只用电流表/或 CH343 供电无日志通路 | 仅有 R-3 三段功耗数据 |
| R-1 复测（清 ARP/重连后更长窗口） | 本轮收尾时间有限，仅完成 3 次 10—12 s 短窗，均显示空口丢包 | R-1 判 FAIL，需环境侧排查后复测 |
| R-2（M12/M13 1 min / 10 min） | §1 脚本已改，但后半程空口丢包（R-1 FAIL、ack 超时抖动）会污染 RTT 样本，未再安排 10 min 静置窗 | 记为未执行；待空口稳定后按 `DWGC_Host` 或 udp_recv 重跑 |
| 固件 `firmware\releases\v0.9.57` 双版本归档与 README 同步 | 非本轮验证范围，且改固件/归档需先经负责人同意（红线 §8.2 未 commit） | 留待后续归档 |

---

## 七、v0.9.58 复测（USBPcap 正式方法与固件修复，2026-12-23）

### 7.1 本轮改动与根因修正

- **USBPcap 正式方法就绪**：`D:\Tools` 的 USBPcap 1.5.4 服务 `USBPcap` 运行；管理员重启 USB 根集线器（`pnputil /restart-device "USB\ROOT_HUB30\4&2E20B1C6&0&0"`）后 `\\.\USBPcap1` 可用，启动 `tshark -i \\.\USBPcap1` 抓包成功。抓包确认 HID IN 端点 **0x83、bInterval=1 ms** 与 12 B 报告。
- **修正 v0.9.57 的归因**：v0.9.57 报告把主机侧 HID 只有 50—130 条/s 归因于「5 ms 节拍被 loop/SendReport 拖住」，因此 v0.9.58 先把发送搬到 `hidTask` 并改非阻塞 `tud_hid_n_ready/tud_hid_n_report`。但首版 v0.9.58 实测仍只有约 60—90 条/s。随后在 `hidTask` 内加每秒 `# hidq` 诊断（`tick=200` 证明 5 ms 任务准点运行；**`busy=0`、`wait_avg≈9—10 µs`、`wait_max≤22 µs` 证明端点始终就绪，USB/主机/任务优先级不是瓶颈**；`due=54—88` 证明是发送判据把拍去掉了）。根因为：
  1. HID 发送仍沿用「轴/键变化才发 + 静止 100 ms 心跳」的 `changed` 判据——球杆保持稳态或端点保持时 `changed` 多数拍为 false，5 ms 拍被大量跳过；
  2. 待机时摇杆轴仍有 ±2—4 个 HID 计数残余抖动、扳机有 ±9—11 计数抖动，`changed` 被噪声反复触发，把 100 ms 心跳打成 20—60 条/s。
- **v0.9.58 最终修复（源码：`firmware\DWGC_Joystick\DWGC_Joystick.ino`、`config.h`）**：
  1. `hidTask`（core 1、优先级 4、`vTaskDelayUntil(pdMS_TO_TICKS(5))`）保持 5 ms（200 Hz）节拍；`tud_hid_n_ready(0)` 非阻塞发送；若某拍未 ready，在本拍内以 100 µs 粒度小窗等最多 1.5 ms（实机从未触发 busy）。
  2. 新增 `HID_TRIG_DEADBAND 12`：扳机 HID 计数 |rx|<12 归 0（只作用于 HID，不影响采样/滤波/UDP）。
  3. 新增 `HID_AXIS_DEADBAND 8`：摇杆四轴 HID 计数 |v|<8（约 3% 满量程）归 0，专治待机 ±2—4 计数抖动（只作用于 HID）。
  4. 新增 `HID_STREAM_TH 10`：任一摇杆轴 |v|≥10、或扳机/按键非 0 即判 `active`，**使用中每 5 ms 都发、不再等 `changed`**；松手回到阈值以下后恢复 100 ms 心跳（10 Hz）。报文格式/描述符/UDP 判据/pins 均未改；保留每秒一行 `# hidq tick/due/busy/sent/wait` 串口诊断。
- **构建与烧录**：`_build_v0958` 增量构建（`_audit\build_v0958_tick4.log`，exit 0；Sketch 1,083,589 B / 82%，RAM 96,068 B / 29%）；`DWGC_Joystick.ino.bin` 1,083,840 B，SHA256 `08FB90ADE2AD0ECCAD876F4C43753D354C263528A01E6D757458737D0DA0329F`；四镜像 0x0/0x8000/0xe000/0x10000 全写（`_audit\v0958_upload_tick5.log`，Hash verified；COM15 下载口 → 应用口 COM16）。V-0 版本确认：本次未重新抓到启动横幅；但烧录哈希与源码构建一致，运行中每秒出现新增 `# hidq` 行，可确认运行的是本修复版。

### 7.2 USBPcap 正式方法结果（C2：BOTH、无客户端、无上位机）

- 抓包：`D:\DWGC\_t\20261223-v0958-V1-usbpcap3.pcapng`（120 s 抓包文件，其中 HID 有效段 78.1 s，USBPcap，端点 0x83；USBPcap 对每笔 IN 同时写 host/device 两条对称帧，分析只取 device 侧 `usb.src=1.27.3` 完成帧，每笔报告计 1 次）。
- 汇总：`D:\DWGC\_t\20261223-v0958-V1-usbpcap.summary.txt`。
- 采集过程：上电静置 → 用户把左摇杆推到底并保持 30 s → 松开；设备模式 BOTH、无客户端、无上位机，csv=off。

| 指标 | 静止段（2.0—32.0 s，30 s） | 推杆段（35.87—66.17 s，30.30 s） | 判据 | 判定 |
|---|---|---|---|---|
| HID IN 报告数 | 301 | 6061 | 静止≈300；推杆≥150 fps | PASS |
| 平均报告率 | 10.03 条/s | **200.0 条/s** | 静止≈10/s；推杆≥150/s | PASS |
| 间隔均值 | 100.00 ms | 5.000 ms | — | — |
| P50 | 100.00 ms | **5.000 ms** | 推杆 ≤5.5 ms | PASS |
| P95 | 100.04 ms | **5.033 ms** | 推杆 ≤6.5 ms | PASS |
| min / max | 99.00 / 101.03 ms | 4.742 / **5.229 ms** | 推杆 max ≤12 ms | PASS |
| 异常/突发 | 90—110 ms 外 0 个；≤6 ms 0 个 | 6061 个间隔中 6061 个≈5 ms（≤6.5 ms 占 100%） | 静止无 ≤6 ms 连续报告、全在 100±10 ms | PASS |

- 推杆段 HID 报告 `usbhid.data` 为 `03 8d/8e/89 ...`（x≈−115，稳定偏转），确认不是空闲心跳。
- 串口设备侧旁证（`_t\20261223-v0958-hidq-idle3.log`、`_t\20261223-v0958-hidq-push4.log`）：静止每窗 `tick=200 due=10 busy=0 sent=10`；推杆保持连续 9 个整秒 `tick=200 due=200 busy=0 sent=200 wait_avg=8—9 us wait_max=20—22 us`；松手后回到 `due=10`（过渡数秒后稳定）。

### 7.3 修正后的判定（仅限已重测项）

| 项目 | v0.9.57 原判定 | v0.9.58 复测结论 | 依据 |
|---|---|---|---|
| V-1 HID 刷新率观测（USBPcap 正式方法） | FAIL（方法降级 Win32；速率 63—110 条/s、P95 22—75 ms） | **PASS（仅 C2 工况）**：推杆 200.0 fps、P50 5.000 ms、P95 5.033 ms、max 5.229 ms；静止 10.03 条/s、100.00/100.04 ms、无 ≤6 ms 突发 | §7.2；`20261223-v0958-V1-usbpcap.summary.txt` |
| V-1 跨工况比对（C1/C2/C3 P95 互差≤1 ms） | — | **未执行**（本轮只完成 C2；C1 需 Wi-Fi 连 AP + 上位机 ack，C3 需切 HID-only，未重测） | 不宣称 V-1 全项通过 |
| V-6 待机段 HID 心跳三项 | FAIL（32.58 条/s，P50 19.95 ms，最长连续 ≤6 ms 报告 8 个） | **PASS（仅待机 HID 三项）**：301 条/30 s=10.03/s，P50 100.00 ms、P95 100.04 ms、90—110 ms 外 0 个、无 ≤6 ms 报告 | §7.2；`20261223-v0958-hidq-idle3.log` |
| V-6 唤醒/深睡重测 | PASS（边界） | 未重测，维持原判 | — |
| V-2 / V-4a / V-4b / V-4c / V-5 / V-7 / R-1 / R-3 / R-4 / V-3 | 见 §二 | 未在 v0.9.58 下重测，维持 v0.9.57 原判（其中 V-4a/V-7 的 HID 间隔短板预期随本次修复改善，但未实测不判 PASS） | — |

### 7.4 结论边界

- **可以确认的**：v0.9.58 修复后，在 BOTH 无客户端工况下，HID 端点真的以 200 Hz（5 ms）持续出报告，主机侧 USBPcap 实测 P95 5.033 ms、max 5.229 ms；待机稳定 10 Hz（P95 100.04 ms、无短突发）。HID 带宽对 PC 轮询/任务优先级不再受限；先前 v0.9.57 的 HID 间隔类失败根因是**软件发送判据（changed 去重）与待机噪声**，不是 USB 主机或 `hidTask` 调度。
- **未确认的**：USBPcap 只测 C2；C1（连 AP + 上位机 ack）与 C3（HID-only）未重测，跨工况 P95 互差≤1 ms 未判；V-2 `dt_us`带外、V-4a linklost、V-7 按键时延、R-1 空口丢包等也未在 v0.9.58 下重测。因此**整份验收仍不能宣称总体 PASS**，仅修正上表列出的三项（V-1 C2、V-6 待机 HID 三项）。本报告未放宽任何阈值。

