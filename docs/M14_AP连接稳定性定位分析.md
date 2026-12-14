# M14 测试中「DWGC-AP 连接不稳定」定位分析（v2，含 12-14 新现象）

> 只做定位与建议，不改代码。所有判断都带文件路径与行号。
> 结论分三档：**已证**（有数据/日志）、**高度疑似**（代码可解释、缺现场证据）、**待验证**。
>
> **v2 变更**：新增 12-14「扫不到 DWGC-AP + 丢包 71%—81%」的定位（§1—§7），并纳入「8 小时续航测试后第二天开机异常」的时间线。
> 原 v1 的「丢包/链路判定」分析保留在 §8，作为 M14 指标口径与历史复盘。

---

## 0 结论速览

今天这个现象**和 12-11 的 M14 丢包不是同一类问题**。三组事实放在一起：

| 事实 | 含义 |
|---|---|
| 丢包 71.03% / 81.88%，但 RSSI 有 −42/−48 dBm | 近场信号很强却几乎收不到 —— 不是距离/带宽问题 |
| `softap=1 ch=11 txp=80 ps=0`，电脑扫到 4 个别的 AP，**唯独没有 DWGC-AP** | 配置层全对，射频层不可见 |
| `p` 清 NVS 后重启无效 | 已排除「命名空间里残留脏配置」这一层（且 `erase=0` 其实是成功，见 §3） |
| 昨天 8 h 续航测试全程 100 fps、0 复位、0 静默，今天开机就坏 | **没有任何代码或持久化状态能解释「昨天好今天坏」**（§4 逐键核对） |

**排序（针对今天的新现象）**：

| 序 | 原因 | 置信度 | 一句话判据 |
|---|---|---|---|
| **A1** | **`esp_wifi_start()` / AP 接口没真正起来，而 `softAP=1` 只证明「配置写进驱动」** | **高** | 加 `AP_START` 事件后若**没有** `[evt] AP_START` → 就是它 |
| **A2** | **PHY 校准数据 / NVS 分区级损坏**（12-09 同款故障，当时只有 `erase-flash` 修好） | 高 | `p` 无效 + `erase-flash` 有效 → 是它；横幅里 `# nvs:` 是否报 `no valid param blob` 也能佐证 |
| A3 | 供电/功放：TX 峰值把 5 V 轨压塌，或 PA 在 8 h 满功率后被伤 | 中 | 心跳 `rail_mv` 掉到 <3.1 V；换电源立刻好 |
| A4 | `loop()` 每圈调 `softAPgetStationNum()`（高频进驱动）饿死 Wi-Fi 任务 | 中低 | 改成 100 ms 缓存一次后 AP 立刻可见 |
| A5 | 隐藏 SSID / 后续逻辑停 AP / 国家码 —— **代码层面已排除**（§2.2、§2.4） | 低 | 读回 `esp_wifi_get_config` 的 `ssid_hidden` 与 `country` 均为默认 |
| A6 | 持久化状态把 WiFi/上报关掉（如 `mode=OUT_HID`）—— **不能解释「扫不到」** | 低 | 心跳里的 `mode` 字段；但 AP 与 outMode 无关 |

**最快一步见 §6：烧一次仓库里现成的 `firmware/WifiDiag`，只看有没有 `[evt] AP_START beacon on` 这一行。**

---

## 1 今天的新现象：事实清单与时间线

| 时间 | 事件 |
|---|---|
| 12-13 22:23 起 | 8 h 续航测试（`_t/w0_m29_soak_1213_2223.csv`）。全程 28,797 s：`fps` 98.89—101.02（窗口全 ≥90）、`resets=0`、`silences=0`、`rail_mv` 3199—3423、`clients` 1→2、`uptime` 单调涨到 28,963 s（说明**没进过 900 s 自动深睡**，否则 uptime 会归零） |
| 12-14 开机 | 电脑扫不到 `DWGC-AP`；连接态下丢包 71.03% / 81.88%；COM14 读到 `softap=1 ch=11 txp=80 ps=0` |
| 12-14 | `p` 返回 `erase=0`，重启无效 |

**8 h 数据本身就是一条重要反证**：那一夜没有复位、没有静默、没有掉压、没有待机，100 fps 稳定 —— 所以「长跑把固件跑挂了」「长跑把 WiFi 任务饿死了」这类解释与数据不符。**故障发生在最后一次断电→再上电这个边界上。**

另外注意两个互相矛盾的点，必须先把它们分开：

- **RSSI −42/−48 dBm 只可能来自「已关联」状态**（Windows 的 RSSI 是当前服务 AP 的测量值）。若 AP 一个信标都不发，Windows 活不过几十秒就会掉关联、RSSI 变空。
- **扫描列表里没有 DWGC-AP** 说明那一刻没收到它的信标。

两者同时成立只有三种可能：
1. **RSSI 是缓存值**（`netsh wlan show interfaces` 的 RSSI 在断开后仍显示旧值，或每 2 s 采一次数值完全不变）；
2. **信标在发，但扫描时漏掉**（扫描窗口/信道停留时间问题，或 SSID 为空/乱码，Windows 归到「隐藏的网络」）；
3. **两次观察不是同一时刻**（先跑丢包、后扫描，中间 AP 掉了）。

这也决定了下面的判别顺序。

---

## 2 逐条回答点名的四个问题

### 2.1 `softAP` 写完之后，到底有没有 `esp_wifi_start` / `set_mode`？返回值去哪了？

代码原文（`firmware/DWGC_Joystick/DWGC_Joystick.ino:1136-1144`）：

```cpp
WiFi.persistent(false);
WiFi.mode(WIFI_AP);                       // ← 返回 bool，被丢弃
bool apOk = WiFi.softAP(WIFI_SSID, WIFI_PASS, WIFI_CHANNEL, 0, WIFI_MAX_CONN);
WiFi.setSleep(false);                     // ← 返回 bool，被丢弃
applyWifiProtocol();                      // ← WIFI_LEGACY_ONLY=0 时整个函数体被预编译掉
udp.begin(UDP_PORT);
```

结论（**已证**，代码层）：

1. `WiFi.mode(WIFI_AP)` 的返回值**没有接**。它内部才是 `esp_wifi_set_mode()` + `esp_wifi_start()` 的地方；一旦这里失败，后面没有任何提示。
2. `WiFi.softAP()` 的返回值 `apOk` **只代表 `esp_wifi_set_config()` 成功**。在 Arduino 3.x 里 `softAP()` 先 `enableAP(true)`，而 `enableAP` → `mode(WIFI_AP)`；此时 mode 已经是 AP，`mode()` 在「当前模式 == 目标模式」时直接返回 true，**不会重新 `esp_wifi_start()`**，随后只做 `esp_wifi_set_config()`（3.x 源码行为；不同 core 版本细节可能不同，但「`softap=1` ≠ 射频已开」这一点与版本无关）。所以：
   > **`softap=1` 的语义是「配置写进去了」，不是「射频起来了」，更不是「信标在发」。**
3. 横幅里的三个"正常"信号同样证明不了射频（`.ino:1165-1171`）：
   - `ch=%d` 来自 `WiFi.channel()`；
   - `txp=%d` 来自 `WiFi.getTxPower()`（80 = 80×0.25 = 20 dBm，单位正确）；
   - `ps=%d` 来自 `WiFi.getSleep()`（Arduino 侧缓存的布尔值）；
   - `mode=%d` 来自 `WiFi.getMode()`（**配置的模式**，不是「接口已 start」）。
   - `AP=... IP=192.168.4.1` 来自 `softAPIP()`，那是 netif 上的静态地址 —— 这一点代码注释自己都写了（`.ino:1144-1147`：「softAP 启动失败也照样返回 192.168.4.1」）。
4. **整份固件没有注册任何 `WIFI_EVENT` 回调**（grep `WIFI_EVENT`/`onEvent` 无命中）。所以 `AP_START`、`AP_STACONNECTED`、`AP_STADISCONNECTED(reason)` 三个事件一个都没采集 —— 这就是「参数全对却扫不到」查不下去的根因：**现有日志里没有任何一个信号能区分「没 start」和「start 了没发信标」**。
5. `applyWifiProtocol()`（`.ino:999-1005`）在 `WIFI_LEGACY_ONLY=0` 时是空函数，**可以排除「置 11b/g 把 AP 弄挂」**；但注意它只打印 `esp_wifi_set_protocol` 的错误码、不做任何补救，将来开 `=1` 做 M14 对照时要把这条算进去。

> 另外：`w` 命令（`.ino:1695-1704`）只是再调一次 `softAP()`，没有 `stop/start`，也没有 `WiFi.mode()` —— 如果问题在「接口没 start」，**`w` 永远修不好**，这与现场「按 `w`/重启都无效」一致。

### 2.2 有没有被隐藏 SSID，或被后续逻辑停掉？

- **隐藏 SSID：已排除**。两处 `softAP()` 调用的第 4 个参数都是 `0`（`.ino:1138`、`.ino:1698`），即 `ssid_hidden=0`；没有第三处 softAP 调用。
- **后续停 AP：已排除**。全文件 grep `esp_wifi_stop` / `WIFI_OFF` / `WiFi.disconnect` **零命中**；唯一的「关射频」路径是 `doDeepSleep()`（`.ino:950-973`），那是整芯片断电、醒来复位重启，会重新建 AP。
- 因此「AP 被代码关掉」不成立。**但「AP 从来没有 start 成功」不在这个结论范围内**（见 2.1 第 2 点）。

### 2.3 初始化顺序与阻塞（WiFi vs ADC / esp_timer / OLED / HID）

实际顺序（`.ino:1008-1151`）：

| 序 | 动作 | 位置 | 备注 |
|---|---|---|---|
| 1 | `Gamepad.begin(); USB.begin(); Serial.begin(115200); delay(300)` | 1010-1013 | TinyUSB 复合设备先起 |
| 2 | ADC 分辨率/衰减、按键上拉、参数装载、`loadParams()` | 1015-1085 | 读 NVS（`dwgc` 命名空间） |
| 3 | `readMvStable` × 6 × 70 次测单次采样耗时 | 1089-1100 | **约 63 ms 阻塞** |
| 4 | **`esp_timer_start_periodic(..., 5 ms)`** | 1102-1111 | **采样在 Wi-Fi 之前就开始跑** |
| 5 | `WiFi.persistent(false); WiFi.mode(WIFI_AP); softAP(); setSleep(); udp.begin()` | 1136-1144 | 此时采样回调已按 200 Hz 抢 core 0 |
| 6 | `oledBegin()`（I2C 初始化 + 全屏刷新 ≈25 ms）+ 建 core 0 低优先级任务 | 1147-1149、864 | Wi-Fi 之后 |

可以说的：
- **第 4 步在第 5 步之前**，也就是 `esp_wifi_init` / PHY 校准期间，core 0 上已经有每 5 ms 一次、约 900 µs 的 ADC 读取（`cost=906-910`，占空 18%）。这不必然出错（ADC1 与 Wi-Fi 不冲突，见 §8.3），但**属于可疑的时序耦合，值得做一次 A/B：把 `esp_timer_start_periodic` 挪到 AP 起来之后**。
- 各步骤本身没有「会把 AP 卡死」的长阻塞：`delay(300)`、63 ms 的采样测速、25 ms 的 OLED 全屏，都是有限时长。
- HID/USB 与射频无共用资源，`USB.begin()` 在 Wi-Fi 之前不构成风险。

### 2.4 射频是否因省电 / 国家码 / 错误路径没真正开

- **省电**：`WiFi.setSleep(false)`（`.ino:1142`、`:1699`）对应 `esp_wifi_set_ps(WIFI_PS_NONE)`，该 API 的语义是 **STA 省电策略**；AP-only 下它对 AP 的信标/射频没有作用，`getSleep()` 只是 Arduino 缓存的布尔值，**`ps=0` 不能当「AP 射频已开」的证据**。要用 `esp_wifi_get_ps()` 回读才算数。
- **国家码**：全文件没有 `setCountry` / `esp_wifi_set_country`，走 IDF 默认；ch11 在所有常用区域都合法，**基本可排除**，但可在排障时回读一次。
- **错误路径**：`esp_timer_create`（`.ino:1110`）、`esp_wifi_set_protocol`（`:1001`）、`WiFi.mode` / `setSleep` 的返回值都没有参与判断；唯一被保存的 `apOk` 也只覆盖 `set_config`。**「错误路径静默通过」是这个固件的系统性问题**，不是单点 bug。

---

## 3 `p` 返回 `erase=0` 的真实含义（纠正一个误读）

`firmware/DWGC_Joystick/DWGC_Joystick.ino:794-809`：

```cpp
esp_err_t e = nvs_open(nsList[i], NVS_READWRITE, &h);
if (e != ESP_OK) { Serial.printf("# purge %s: open failed (%d)\r\n", ...); continue; }
esp_err_t e2 = nvs_erase_all(h);
esp_err_t e3 = nvs_commit(h);
Serial.printf("# purge %s: erase=%d commit=%d\r\n", ..., (int)e2, (int)e3);
```

- `erase=0` 是 **`ESP_OK`**，即**擦除成功**。注意 `nvs_open(..., NVS_READWRITE)` 对**不存在的命名空间会自动创建**，所以「erase=0 说明命名空间不存在」这个推断本身不成立；只有当分区不可用/无空页/未初始化时才会走 `# purge xxx: open failed (code)` 分支。
- 所以现场实际发生的是：**`nvs.net80211` 与 `phy` 两个命名空间都被成功清空并 commit，重启后 AP 仍然不可见。**

这条纠正很重要，它把结论往两个方向推：

1. **「命名空间里残留了脏的 WiFi 配置」已被排除**（已经擦干净了）；
2. 剩下的可能是 **NVS 分区/页级损坏**（`nvs_erase_all` 返回 OK 但损坏页仍不可用）、**PHY 校准数据存放在别处（独立分区/efuse）**，或者**问题根本不在 NVS**（在驱动 start 或射频硬件）。12-09 那次是 `erase-flash` 全片擦除才好的，与「命名空间级擦除无效」完全吻合。

---

## 4 8 小时续航测试能解释什么、不能解释什么

### 4.1 运行时会写 NVS 的只有两处，且都与人手操作绑定

| 触发 | 位置 | 写入内容 |
|---|---|---|
| 首次上电无有效标定 | `.ino:1072` | 一份 `ParamBlob` |
| 串口 `c`（一键校准） | `.ino:1640` | 中位 + 极值 + 死区等 |
| 串口 `z`（只重取中位） | `.ino:1664` | 中位 |
| 串口 `m`（切输出模式） | `.ino:1686` | **含 `mode` 字段** |
| 串口 `+` / `-`（调死区） | `.ino:1782` | 死区 |
| 启动时扳机死区低于编译值 | `.ino:769-773` | 抬到 70 mV 并回写（只发生一次） |

持久化键只有 `dwgc/cfgA`、`dwgc/cfgB` 两个二进制块（`ParamBlob`，`.ino:606-616`），**没有一个字段能关掉 Wi-Fi**。开机读回的唯一"行为开关"是 `mode`（`.ino:777`）。

- `mode=OUT_HID` 会让 UDP/心跳全停（`.ino:1234`、`:1345`），表现是**100% 收不到**，而且 **AP 照样在广播**。今天收到 19%—29%，且扫不到 AP，**与此不符 → 可以排除 `mode` 被写坏**。
- `g_idleEn`（待机总开关）与 `g_autoZeroEn`（自动零点）**都不落盘**（`.ino:1712-1716` 注释写明「不落盘：重启后回到默认开」），所以不存在「昨晚被关掉、今天读回」的情况。

### 4.2 8 h 期间没有任何写入窗口

soak 脚本 `tools/m29_soak.py` 只收包 + 回 ack（`:100-125`），不发串口命令；8 h 的 CSV 里 `resets=0`、`silences=0`、`uptime` 连续涨到 28,963 s。**期间没有按键、没有复位、没有深睡唤醒**，因此固件层没有 NVS 写。

### 4.3 那"昨天好今天坏"只能是这三类

1. **驱动自己写的状态**：PHY 校准数据（`phy` 命名空间/独立分区）由 Wi-Fi 驱动在初始化/停止时写入，**不受 `WiFi.persistent(false)` 管**。最后一次断电如果正好落在 PHY 写 NVS 的窗口（上电后最初几秒），就会留下半写数据 —— 而 12-14 开机正好是下一次加载它的时刻。**这是唯一能解释「跑的时候完全正常、下次开机才坏」的机制。**
2. **硬件/供电**：8 h 满功率 20 dBm 后 PA 或天线/馈点劣化；或今天用的电源（跑完 8 h 的电池包/弱 USB 口）在 TX 峰值时压塌 5 V 轨。
3. **分区级损坏**：需要 `erase-flash` 才能重建（与 `p` 无效一致）。

> 顺带：8 h 里 `clients` 出现过 **2**，`WIFI_MAX_CONN=2` 正好占满。这不会导致今天扫不到，但说明现场可能同时有第二台设备（手机/另一台电脑）在抢 .2 这个地址；`tools/run_5m_loss_test.ps1:244-249` 会对此告警。

---

## 5 原因排序（针对「扫不到 + 发端不出」）

### A1　AP 接口没有真正 start，而现有日志全是「配置层绿灯」——**先查这条**

- 证据：§2.1 五条。
- 为什么现在才暴露：12-09 那次也是 `softAP=1` 但扫不到，最后靠「`erase-flash` + 重烧」恢复。当时没有把 `AP_START` 的判据固化进主固件，**同一个盲区留到了今天**。
- 判别：见 §6 的一步法。

### A2　PHY 校准 / NVS 分区级损坏

- 证据：`p` 擦命名空间成功但无效（§3）；12-09 同款故障只有 `erase-flash` 修好（`docs/项目状态.md:193-199`、《项目问题与解决记录》「NVS 中 WiFi/AP 配置损坏」）。
- 判别：先看横幅有没有 `# nvs: no valid param blob, using compile-time defaults`，以及 `# center` 是否回到 1650 标称（若标定丢了，说明 NVS 分区整体不可用，而不是某一个命名空间）。
- 处置：`esptool erase-flash` → 重烧 → `c` 重新标定。**这一步会丢标定，先记下当前 `v` 的五路数值。**

### A3　供电 / 功放

- 证据：整机 0.771 W（M30）留有余量，但那是 5.14 V 下测的；今天若是 8 h 后的电池包，5 V 侧可能已经掉到 LDO 压差边缘。
- 判别：看 `# hz ... bat=` 与心跳 `rail_mv`；同时用 USB 电压电流表看 TX 峰值时 5 V 是否下陷；换一个已知良好的 5V/2.4A 电源复测。
- 若换电源后 RSSI/丢包恢复 → 是供电；若 `rail_mv` 一直 3.2 V 且仍扫不到 → 看 A1/A2/硬件。

### A4　`loop()` 高频进驱动

- `.ino:1183` 每圈主循环都调 `WiFi.softAPgetStationNum()`；`loop()` 没有节流，实际频率可达每秒上万次。该调用要进 Wi-Fi 驱动取 station 表，**与 Wi-Fi 任务抢同一把锁**。
- 它在 8 h 里没出事（说明单独不足以致命），但会放大 TX/信标调度的延迟。
- 判别：把该调用改成 50—100 ms 缓存一次（3 行改动），若 AP 立刻可见 → 命中。

### A5　已排除项（写进报告，避免重复怀疑）

- 隐藏 SSID：`ssid_hidden=0`（§2.2）。
- 后续停 AP：无 `esp_wifi_stop`/`WIFI_OFF`（§2.2）。
- 国家码/信道：未设置，默认；ch11 合法（§2.4）。
- 省电：`ps=0` 只是 STA 语义（§2.4）。
- 带宽/负载：0.128 Mbps vs 54 Mbps（§8.3）。
- ADC2 冲突：6 路全在 ADC1（`pins.h:11-19`）。
- 内存：8 h 前后 heap 稳定（12-07 WifiDiag 10 min 30 s 只掉 3 KB）。

---

## 6 最快判别：一次烧录、一行日志

**烧 `firmware/WifiDiag/WifiDiag.ino`（仓库现成、已实测可用），只看有没有这一行：**

```
[evt] AP_START  beacon on
```

这一行就是「AP 接口是否真的 start 了」的唯一硬证据；它由 `WIFI_EVENT_AP_START` 回调打印（`WifiDiag.ino:91-93`），而 `softAP()` 的返回值只代表 `set_config`（§2.1）。

| 观察 | 结论 | 下一步 |
|---|---|---|
| **没有** `AP_START` | **AP 未启动**（`esp_wifi_init`/`esp_wifi_start` 失败：NVS init 失败、驱动卡死、内存不足） | 看 `[ap] softAP(...) -> FAIL` 与 `[chip] heap`；再 `erase-flash` 重烧（A2） |
| 有 `AP_START`，30 cm 处手机/电脑仍扫不到 | **信标没发出去**（PHY 校准/PA/天线/供电） | 换电源复测 → 仍不行则 `erase-flash` → 仍不行判射频硬件 |
| 有 `AP_START` 且能扫到，但连着就掉 | AP 已工作，问题在客户端/链路 | 回到 §8.5 的 P1/P2 检查 |
| `[ap] readback ssid="" / auth=0` | 配置没写进驱动 | 查 `esp_wifi_set_config` 返回值与 NVS init |

配套的三条零成本观察（同一分钟就能做完，强烈建议一起做）：

1. **`netsh wlan show interfaces`**：看 `State` / `SSID` / `BSSID` / `RSSI`。
   - 若 `State: connected` 且 `BSSID = 12:bd:a3:63:00:9c`，说明信标在发 → 之前的"扫不到"是扫描时刻/缓存问题；
   - 若 `State: disconnected` 而界面仍显示 −42 dBm → **RSSI 是缓存值**，AP 确实没发信标；
   - 每 2 s 采一次，数值**完全不变**也是缓存值的特征。
2. **`netsh wlan show networks mode=bssid`**：不只看 SSID，**查 AP MAC `12:bd:a3:63:00:9c` 在不在列表里**。
   - MAC 在、SSID 是空的/乱码 → SSID 被写坏（NVS）；
   - MAC 不在 → 没有信标，回到 §6 主表。
3. **设备横幅**：`# nvs:`、`# center`、`# ap:` 三行。
   - `# nvs: no valid param blob` 或 `# center` 变成 1650 标称 → NVS 分区级损坏（A2）；
   - `# ap: softap=1 ... mode=1` → 只是配置层。

> 若手边有支持监听模式的网卡，最后再补一步：Wireshark 抓 ch11 上 `wlan.fc.type_subtype == 0x08` 且 `wlan.bssid == 12:bd:a3:63:00:9c` 的信标。**有信标 = 射频正常，问题在客户端/丢包；无信标 = 发端问题**，与 §6 主表互证。

---

## 7 后续验证矩阵与修复建议

| # | 动作 | 成本 | 判据 | 若命中 |
|---|---|---|---|---|
| V1 | 烧 `WifiDiag` 看 `AP_START` | 5 min | 见 §6 | 分流 A1 / A2 |
| V2 | `netsh wlan show interfaces` + `show networks mode=bssid` 查 MAC | 2 min | 见 §6 | 区分"没信标"与"信标在但 SSID 坏" |
| V3 | 换 5V/2.4A 电源 + USB 表看峰值压降 | 10 min | 5 V 不低于 4.75 V | A3 |
| V4 | `erase-flash` 全片擦除 → 重烧 → `c` 重标 | 15 min | AP 是否恢复 | A2（若恢复，务必记录"恢复后第几天再犯"） |
| V5 | 把 `esp_timer_start_periodic` 挪到 AP 起来之后 | 1 次编译 | AP 是否恢复 | §2.3 的时序耦合 |
| V6 | `softAPgetStationNum()` 改 100 ms 缓存 | 1 次编译 | AP 是否恢复 / 丢包是否下降 | A4 |
| V7 | 同板做 STA 反连手机热点（AP_STA 模式） | 15 min | 能否关联并拿到 IP | 能 → PA/天线正常，问题在 AP 侧；不能 → 射频硬件 |

**修复建议（按代价排序，均不改报文，不需要六处同步）**：

1. **把 AP_START / STA JOIN / STA DROP(reason) 事件回调搬进主固件**（照抄 `WifiDiag.ino:88-116`），并在横幅加 `esp_reset_reason()` + `RTC_DATA_ATTR` 启动计数（`WifiDiag.ino:42,132-136`）。这是唯一能把「没 start / 没信标 / 客户端走了 / 复位了」四件事分开的手段。
2. **显式 `esp_wifi_start()` 并检查返回值**，同时把 `WiFi.mode()` / `setSleep()` / `esp_timer_create()` 的返回值纳入判断（当前全部静默丢弃）。
3. **回读真实生效值**：`esp_wifi_get_config(WIFI_IF_AP)`（ssid/ssid_hidden/authmode/max_connection）、`esp_wifi_get_channel`、`esp_wifi_get_bandwidth`、`esp_wifi_get_tx_power`、`esp_wifi_get_country`，替换现在只打印缓存值的 `# ap:` 行。
4. **AP 参数显式化**：`esp_wifi_set_bandwidth(WIFI_IF_AP, WIFI_BW_HT20)`、`esp_wifi_set_inactive_time(WIFI_IF_AP, 30)`；测试期 `WIFI_MAX_CONN=1`。
5. **`p` 命令升级**：现在只擦命名空间；增加「擦 nvs 分区 + 重启」的二级命令（等价于 `nvs_flash_erase()`），避免每次都得上电脑跑 `erase-flash`，但**保留 `erase-flash` 作为最后手段**。
6. **`loop()` 节流**：`softAPgetStationNum()` 100 ms 缓存一次；发送速率判活改用 ack 时间（见 §8.5 P3）。
7. **上电顺序**：把采样定时器启动挪到 AP 之后（V5），并把开机 `saveParams()`（`.ino:1072`、`:773`）推迟到 Wi-Fi 稳定之后，减少「上电瞬间写 flash」与 PHY 校准争 flash 的窗口。

---

## 8 M14 正式口径与历史复盘（v1 保留）

### 8.1 正式口径（以方案书为准）

《工程方案与指标量化书》表1：**M14 丢包率 ≤0.5%（5 m 同房间，连续 10 min），判定方法 Wireshark 抓包比对序号，必达**。
表5 测试条件：距离 5 m 同房间无隔墙；**信道固定 1/6/11 之一，关闭自动选信道**；§4.2 空口预算明确写「同房间直连，**关闭省电模式**，固定信道」。

> README §7 的「一次 60 s 黑洞」写法已被 12-13 复核推翻（`docs/验收规格台账.md:48`：708 次短断流、最长 0.53 s）。报告以方案书 + 台账为准。

### 8.2 测试时的 AP 负载

1 台电脑；上行 100 帧/s×16 B + 10 心跳/s ≈ **1.76 kB/s**；下行 10 ack/s×2 B；串口断开；OLED 500 ms、WS2812 1 Hz；电脑侧无 Internet。**带宽不是变量。**

### 8.3 已排除

- 不是 ADC2 冲突：6 路全在 ADC1（`pins.h:11-19`）。
- 不是带宽：0.128 Mbps vs 11g 54 Mbps。
- 不是内存：10 min 30 s heap 只掉 3 KB。

### 8.4 12-11 三轮数据复盘（run21/22/23）

| 轮次 | 丢包 | 关键形态 |
|---|---|---|
| run21 | **0.29%** | 24 次短断流，单次中位 5 帧，最长 155 ms；整轮平直 |
| run22 | **1.00%** | 112 次，最长 173 ms；损失集中在第 2 分钟（5.29%）与第 9—10 分钟 |
| run23 | **6.33%** | 708 次，单次中位 3 帧、最长 53 帧（0.53 s）；**第 9 分钟单分钟丢 40.45%** |

三轮同位置、RSSI 稳定 −55…−57 dBm、Windows 全程显示 ch11 —— **AP 没掉、设备没复位（seq 未回绕），丢的是包**。所以这批数据解释 M14 指标未达，**不解释今天的「扫不到」**。

另：12-11 的固件还没有 v0.9.17（发送相位）与 v0.9.19（OLED 移核），设备实发只有 94—95 fps，且当时 `ACK_TIMEOUT_MS=300`。**结论必须在 v0.9.27 上重测。**

### 8.5 仍然成立的三个链路隐患（与今天的问题独立）

- **P1 断线判定过敏**：`config.h:184` `ACK_TIMEOUT_MS=200` + `.ino:1407-1420`；5 m 的 0.2—0.8 s 断流必然触发，表现为「Windows 还连着、摇杆回中 0.2—0.8 s、灯变黄、OLED 打 LOST」。这是「看起来像 AP 不稳」的头号来源。
- **P2 电脑侧省电/漫游**：方案书要求「关闭省电模式」，但 `tools/run_5m_loss_test.ps1` 全文没有相关设置；12-12 记录过「漫游主动性 2→1 使 P95 从 12.29 降到 6.30 ms」；1 m 与 5 m 的「>40 ms 成串到达」频率都是 ~5 次/秒（1 m run16：544 次/125 s），**说明攒批主要来自接收端**。
- **P3 station 表滞后 + 固定单播**：`.ino:1183-1187` 用 `softAPgetStationNum()` 决定 100/10 Hz，而同一文件 `.ino:1388-1390` 写明该表「默认可达数分钟」；`config.h:155` 写死 `HOST_IP 192.168.4.2`，客户端拿到 .3 就会「连着但 0 帧」。

---

## 9 证据索引

| 用途 | 文件 |
|---|---|
| M14 正式口径 | 《无线体感游戏摇杆系统-工程方案与指标量化书》表1 M14 行、表5、§4.2 表2 |
| M14 实测与判定 | `docs/验收规格台账.md:48,120-122` |
| 复现步骤 | `docs/测试手册.md:168-198` |
| 12-11 原始数据 | `_t/20261211-5m-M14_run21/22/23.csv`、`_summary.txt`、`wlan_5m_run21/22/23.log` |
| 1 m 对照 | `_t/20261211-5m-M14_run16.csv`（0.11%） |
| 8 h 续航（12-13） | `_t/w0_m29_soak_1213_2223.csv`（28,797 s / 0 复位 / 0 静默 / rail 3199—3423 mV） |
| AP 初始化 | `firmware/DWGC_Joystick/DWGC_Joystick.ino:1136-1144`、横幅 `:1158-1171` |
| 协议限制开关 | `firmware/DWGC_Joystick/DWGC_Joystick.ino:999-1005`、`config.h:145-153` |
| NVS 擦除 | `firmware/DWGC_Joystick/DWGC_Joystick.ino:794-809` |
| 参数持久化 | `firmware/DWGC_Joystick/DWGC_Joystick.ino:596-780`、写点 `1072/1640/1664/1686/1782` |
| 链路状态机 | `firmware/DWGC_Joystick/config.h:180-186`、`DWGC_Joystick.ino:1400-1425` |
| 心跳字段（clients/rail/uptime） | `firmware/DWGC_Joystick/DWGC_Joystick.ino:1331-1344` |
| 现成的 AP 诊断写法 | `firmware/WifiDiag/WifiDiag.ino:42,73-116,160-172` |
| 关联/功率诊断 | `firmware/WifiCheck/WifiCheck.ino:21-54` |
| 历史同类故障 | `docs/项目状态.md:193-199`、《项目问题与解决记录》「开热点后电脑能搜到却连不上」「NVS 中 WiFi/AP 配置损坏」「5 m 丢包 1.00%」 |
| 测试脚本缺口 | `tools/run_5m_loss_test.ps1:196-249` |
