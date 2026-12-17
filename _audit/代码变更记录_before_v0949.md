# 代码变更记录

> 这份文档记两件事：**当前代码长什么样**，以及**每次改动为什么改**。
> 只记实质改动，纯格式（空行、换行符、缩进）不记。每条必须能定位到文件和位置，必须写清原因与验证方式，不能只写「优化了一下」。

**项目**：无线体感游戏摇杆系统　**最后更新**：2026-12-17 晚（固件 **v0.9.48 已烧板 / ch11 / ONENET_ENABLE=0**；手机端 APK v0.1.6）

---

## 0 怎么读

| 章 | 内容 | 特性 |
| --- | --- | --- |
| 1 | Arduino / ESP32-S3 固件基线 | 描述「此刻代码是什么」，随改随更，不追历史 |
| 2 | Qt 6 上位机基线 | 同上 |
| 3 | 变更流水 | 按日期倒序，每条含改前 / 改后 / 原因 / 验证 |
| 4 | 跨平台契约 | 改一处必须同步的位置，漏改即故障 |
| 5 | 已知问题与待办 | 注释与代码不符、能力边界 |

代码本体在仓库里，本文只摘关键片段，不做代码副本——否则两份会各说各话。

---

## 1 Arduino / ESP32-S3 固件

### 1.1 文件职责

| 文件 | 规模 | 职责 | 依赖 |
| --- | --- | --- | --- |
| `firmware/DWGC_Joystick/DWGC_Joystick.ino` | 约 990 行 | 主程序：采样定时器、环形缓冲、双模输出（HID/UDP 可切换）、心跳与 ack 断线判定、轴值回中、极值校准、漂移检测、NVS 持久化、OLED 与 RGB 指示、无操作待机/关机、串口指令 | Arduino、WiFi、TinyUSB、esp_timer、esp_sleep、Preferences、Adafruit SSD1306/GFX |
| `firmware/DWGC_Joystick/joystick_core.c` | 约 190 行 | 纯 C 信号处理：一阶低通、mV 空间环形死区、两段折线、按轴实测极值的归一化、HID 降位 | 仅 `math.h`，**不依赖 Arduino** |
| `firmware/DWGC_Joystick/joystick_core.h` | 约 100 行 | 上述接口与 `JsConfig` / `JsCalib` / `JsFilter` / `JsAxes` 四个结构体 | — |
| `firmware/DWGC_Joystick/pins.h` | 约 45 行 | 引脚与 ADC 通道定义（含 OLED 8/9、板载 RGB 16） | — |
| `firmware/DWGC_Joystick/config.h` | 约 135 行 | 参数与协议常量（采样、死区、曲线、扳机、NVS、心跳、**ack 链路**、OLED、电源档位、休眠） | — |

`joystick_core.c` 不依赖 Arduino 是刻意设计：算法层能在 PC 上用普通 C 编译器单独编译做单元测试，这是「算法可被复核」的前提。改动这一层不影响硬件，改动硬件层不碰算法。

### 1.2 运行结构（基线）

**采样链路**（`esp_timer` 任务上下文，5 ms 周期）

```
onSampleTimer()
  ├─ 记录 dt，累计 min/max/sum，供 M1 抖动统计
  ├─ readMvStable() × 6        ← 读 6 路 ADC1，转 mV
  ├─ js_filter_update()        ← 一阶低通，alpha 由 tau 反算
  ├─ trackExtremes()           ← 累计各轴到过的端点，供一键校准取极值
  ├─ 供电轨判定                ← vbat × VBAT_DIVIDER，带回差出 g_batLow
  ├─ js_map()                  ← 去中位 → mV 空间环形死区 → 两段折线 → int16
  ├─ readButtons()             ← 3 路按键，20 ms 消抖（连续 4 次一致才翻转）
  ├─ 无操作计时                ← 任一轴出死区或任一键按下即刷新 g_lastActivityMs
  └─ 写环形缓冲 g_ring[256]    ← 带溢出计数 g_drop，不阻塞
```

**上报链路**（`loop()`，每 10 ms）

```
loop()
  ├─ 取环形缓冲最新一帧（wr-1），g_rd 追平 wr
  ├─ 断线回中：g_linkLost 时五路轴值强制 0（**只作用于 UDP/HID 两条对外输出**，串口 CSV 不受影响）
  ├─ 模式 BOTH/UDP：填 Packet → UDP 发 192.168.4.2:4210（16 B，100 帧/s）
  ├─ 模式 BOTH/HID：HID 值变化即发（**变化判据含按键位**），不变时每 100 ms 心跳补发（int8 轴）
  ├─ CSV：半速打印 50 行/s，打**滤波原始轴值** `s.x/s.y/s.x2/s.y2/s.trig`（v0.9.2 起，非对外值），缓冲区 <48 B 则跳过该行
  ├─ 心跳帧 100 ms 一发（16 B，magic 0xA6）
  ├─ 收上位机 ack（2 B，magic 0xA7）：只认包头，抽干接收缓冲
  ├─ 链路判定 100 ms：有 ack 时 300 ms 超时即断线；无 ack 时退回「无客户端 + 3 s」
  ├─ 空闲状态机 250 ms：30 s 待机（关屏停发）→ 15 min 深度休眠（`s` 键可整段关掉）
  ├─ 指示灯 1 s、OLED 500 ms
  ├─ 漂移检测 100 ms：静止样本 5 s 慢平滑，偏 60 mV 持续 60 s 置警
  └─ 每秒打印一次 hz / dt / cost / drop / bat / low / drift / link / ack
```

**并发约定**：采样回调是唯一生产者，`loop()` 是唯一消费者，环形缓冲靠 `g_wr` / `g_rd` 与 `__sync_synchronize()` 做无锁同步。回调内**禁止**打印、联网、阻塞——一旦违反，采样周期立刻被拉长。

### 1.3 关键参数（当前值）

| 参数 | 值 | 出处 | 说明 |
| --- | --- | --- | --- |
| `SAMPLE_HZ` | 200 | `config.h` | 5 ms 定时，`esp_timer` 驱动 |
| `TELEMETRY_HZ` | 100 | `config.h` | 每 2 个采样帧发 1 包 |
| `FILTER_TAU_MS` | 7.0 | `config.h` | α≈0.510，群延迟≈4.8 ms，按 M8 定 |
| `ADC_SAT_MV` | 3100 | `config.h` | **轴归一化基准**（11 dB 实测饱和 3097） |
| `ADC_MAX_MV` | 3300 | `config.h` | 仅记录，不参与归一化 |
| `DEADZONE_MV` | 75 | `config.h` | **环形**死区半径，75/1450≈5.2%（M6 默认 5%）；运行时 `+`/`-` 可调 |
| `CURVE_KNEE_NORM` / `CURVE_LOW_GAIN` | 0.30 / 0.15 | `config.h` | 两段折线拐点/拐点增益（任务书 3(3)） |
| `ACTIVITY_MIN` | 60 | `config.h` | 活动判据最小幅值（摇杆 3% 满量程）。**v0.9.14 新增为 16，v0.9.20 抬到 60**：零点漂 25 个码值时 16 挡不住，待机永不触发 |
| `ACTIVITY_MIN_TRIG` | 300 | `config.h` | **v0.9.21 新增、v0.9.22 定 300**：扳机单独门槛。扳机没有 75 mV 死区遮挡，慢漂残差能到 82—137，必须比摇杆高一个量级 |
| `TRIGGER_DEAD_MV` | **70**（v0.9.26，原 25） | `config.h` | 扳机中位死区。12-13 静置仍有 1.13% 帧漏出 85 mV 尖峰，25 盖不住；70 留 15 mV 余量，低端行程损失 4.9% |
| `TRIGGER_INVERT` | 0 | `config.h` | **v0.9.12 定稿**：本机扳机推下时电压是升高的，所以 0 才对应"推下为正"；串口 `t` 可现场翻转（不落盘） |
| `JS_AXIS_INV_MASK` | 0x05 | `config.h` | **v0.9.10 新增**：四轴符号位掩码，bit0=左X、bit1=左Y、bit2=右X、bit3=右Y。0x05 = 只翻两只杆的 X，实测"往右推为正" |
| `TRIGGER_CURVE` | 0 | `config.h` | 扳机走线性（M10 线性度 ≤3%） |
| `JOY_CENTER_MV` / `JOY_CENTER_REF_MV` | 1650 | `config.h` | 后者是归一化跨度的标称中位，不随校准变 |
| `TRIGGER_SPAN_MV` | 1450 | `config.h` | 前推跨度占位值。**12-10 实测正侧 1469 mV、负侧 1646 mV**（中位 1666 → 3135 / 20 mV），实际以 NVS 里标定值为准，宏只是未标定时的初值 |
| `HID_AXIS_FULL` | 127 | `config.h` | int8 轴，描述符是 8 位 |
| `PACKET_SIZE` | 16 | `config.h` | 见 §4 契约 |
| `HB_SIZE` / `HB_MAGIC` / `HB_PERIOD_MS` | 16 / 0xA6 / 100 | `config.h` | 心跳帧（任务书 1(4)） |
| `ACK_MAGIC` / `ACK_TIMEOUT_MS` / `LINK_CHK_MS` | 0xA7 / **200** / **50**（v0.9.25） | `config.h` | M15 断线判据：上位机每 100 ms 回 ack，50 ms 判一次、200 ms 收不到即断线（理论最坏 250 ms）。300/100 时实测 338 ms 超判据 |
| `AUTOZERO_EN` / `AUTOZERO_QUIET_MS` / `AUTOZERO_STEP_MV` / `AUTOZERO_MAX_MV` | 1 / 2000 / 1.0 / 250（v0.9.26） | `config.h` | 静置自动零点跟踪（10 mV/s、±250 mV、不写 NVS）；串口 `g` 可关。漂移基准 `g_zeroBase` 与跟踪量 `g_zeroAdjust` 分离 |
| `STEP_LO_MV` / `STEP_HI_MV` / `STEP_UP_MS` / `STEP_DOWN_MS` / `STEP_TOTAL_MS` | 1650 / 2650 / 2000 / 6000 / 10000（v0.9.27） | `config.h` | M8 阶跃自测：串口 `x` 注入、200 Hz 逐拍打印 `STEP,...`，10 s 自动结束并恢复 CSV |
| `LINK_LOST_MS` | 3000 | `config.h` | **仅兜底**：从未收到过 ack 的老上位机用「无客户端 + 3 s」 |
| `DRIFT_WIN_MS` / `DRIFT_THRESH_MV` | 60000 / 60.0 | `config.h` | 漂移判据（方案书 M24） |
| `JS_EXT_MIN_SPAN_MV` | 200 | `joystick_core.h` | 实测极值有效判据，低于此值退回标称量程 |
| `NVS_NAMESPACE` / `PARAM_VERSION` | `"dwgc"` / 1 | `config.h` | Preferences 命名空间与格式版本 |
| `VBAT_SRC` | 0 | `config.h` | 0 = 分压接 3V3（只判断电）；1 = 接电池（算百分比） |
| `IDLE_SLEEP_MS` / `IDLE_POWEROFF_MS` | 30000 / 900000 | `config.h` | 30 s 待机（对齐 M28 原文）/ 15 min 深度休眠；`s` 键可关。**`g_idleEn` 默认 1（v0.9.13 恢复）**，横幅 `idle=` 可回读 |
| `WIFI_CHANNEL` / `WIFI_MAX_CONN` | **1** / 2 | `config.h` | **v0.9.42（12-16 傍晚）由 11 改回 1**：12-16 手机实测扫描，ch11 有同频强 AP `CQUST-T`（−42 dBm）与本机（−41 dBm）几乎同强，手机重传 6000+、心跳 ack 大量超时；ch1 只有 −81 dBm 弱 AP。12-11 改 11 的依据（ch1 六个强 AP、ch11 只有两个）是当时的现场，环境已变。**12-10「AX201 在 ch11 关联不上」的结论已推翻**——那次是 softAP 不发信标，与信道无关 |
| WiFi 发射功率（`.ino` `setup()` 与串口 `w` 两处 `WiFi.setTxPower(WIFI_POWER_11dBm)`） | 11 dBm（v0.9.41，12-16 下午） | `.ino` | 20 dBm 发射峰值约 350 mA，与手机充电共用一个 USB 根集线器时把 5 V 拉塌，表现为 `softAP=1` 却一个信标都不发 / 板子掉进 ROM；11 dBm 峰值约 200 mA，5 m 路径损耗约 66 dB、灵敏度 −90 dBm 仍有约 35 dB 余量。**与 12-07「撤限功率」不矛盾**：12-07 是单板 USB 供电复跑 10 min 无复位，12-16 是共用集线器带载场景。交付固件是否保留待拍板 |
| `SEND_PERIOD_IDLE_US` / `CLIENT_GRACE_MS` | 100000 / 1500 | `.ino` | **v0.9.8 新增**：无客户端时降到 10 Hz 发包，避免对空口灌包把 TX 队列堵死 |
| `WIFI_LEGACY_ONLY` | **0**（v0.9.25 关回） | `config.h` | **v0.9.24 新增**：置 1 时在 `softAP()` 之后调 `esp_wifi_set_protocol(WIFI_IF_AP, 11B\|11G)`，AP 只跑传统速率、关掉 11n 的 A-MPDU 聚合，用于 M14 长尾对照实验；`setup()` 与串口 `w` 重试两条路径都会调 `applyWifiProtocol()`，横幅打印 `# wifi: legacy_only=?`。**v0.9.25 为把「ack 提速」与「11g 对照」分开归因，先关回 0** |
| `TX_STALL_LOG_US` | 20000 | `.ino` | **v0.9.8 新增**：`endPacket()` 超过 20 ms 计入 stall，hz 行打印 `stall=`/`stallmax_ms=` |
| `OLED_ENABLE` / `OLED_REFRESH_MS` | 1 / 500 | `config.h` | 屏型号 SSD1306 128×64 @0x3C，I2C 400 kHz |
| `RING_CAP` | 256 | `.ino` | 2 的幂，索引走掩码 |
| `VIBE_ENABLE` / `VIBE_ADDR` / `VIBE_HZ` / `VIBE_FRAME_MS` | 1 / 0x68 / 100 / 100 | `config.h` | MPU6050（GY-521）体感通道（v0.9.30 起）：与 OLED 共用 GPIO8/9，100 Hz 读六轴 → 互补滤波（`VIBE_ALPHA 0.02`，τ≈0.5 s）→ 每 100 ms 另发 6 B `0xAA` 帧（10 帧/s，不并入 16 B 主帧）。`VIBE_TILT_MAX 30°`、`VIBE_TILT_DZ 6°`、`VIBE_FLICK_DPS 120`、`VIBE_FLICK_HOLD 300 ms` |
| `g_vGxOfs/g_vGyOfs/g_vGzOfs`（陀螺零偏） | 开机静止 50 次取均值（**v0.9.43，已烧板**） | `.ino` `vibeBegin()` / `vibeUpdate()` | 未校时实测 gx 零偏 4—5 °/s，互补滤波 α=0.02@100 Hz 会折成约 2° 的稳态 roll 偏置；`vibeUpdate()` 读数减零偏，横幅打印 `# vibe: gyro bias x/y/z=… dps (n=…)`。**实测要求上电时模块静止**：静止残差 `|w|≈0.5~2.4 dps`；若上电时被挪动会学到残余 3~4 dps，把 pitch 拉偏约 1.5° |
| `g_vPitchOfs/g_vRollOfs`（水平零位） | 0（未标定；**v0.9.43，已烧板**） | `.ino` `vibeZeroLevel()` + 串口大写 `Y` | 模块平放按 `Y`：20 次读数平均的 pitch/roll 记为 0°；`vibeUpdate()` 的饱和判定与输出改用 `g_vPitch−g_vPitchOfs`、`g_vRoll−g_vRollOfs`，`y`（`vibePrint()`）多打 `ofs=…/…`。实测平放按 `Y` 得 `ofs=-2.5/+0.8` 后回读 `pitch 0.1~0.5° / roll -0.2~0.1°`；**仅写 RAM，`p` 重启/断电清零** |

### 1.4 引脚（`pins.h`）

| 功能 | GPIO | ADC 通道 |
| --- | --- | --- |
| 左摇杆 X / Y | 1 / 2 | CH0 / CH1 |
| 右摇杆 X / Y | 4 / 6 | CH3 / CH5 |
| 扳机（第 3 只 KY-023 的 RY） | 7 | CH6 |
| 电量（1kΩ×2 分压，上端接 3V3） | 5 | CH4 |
| 按键 A / B / C | 18 / 21 / 47 | 数字，内部上拉 |
| OLED SDA / SCL | **8 / 9** | I2C（**不用 16/17**：GPIO16 是板载 WS2812 数据脚） |
| 板载 WS2812 RGB | 16 | 板载灯，`neopixelWrite()` 驱动，做本地状态提示 |
| USB D− / D+ | 19 / 20 | 原生 USB |

铁律：模拟量只能走 ADC1；模块 VCC 一律 3V3；避开 GPIO0/3/45/46。

---

## 2 Qt 6 上位机

### 2.1 文件职责

| 文件 | 规模 | 职责 |
| --- | --- | --- |
| `host/DWGC_Host/main.cpp` | 约 500 行 | 全部实现：报文解析、三条波形通道、三种数据源、统计栏、心跳 ack 回发与链路状态栏（v0.4）、重绘率统计（v0.5） |
| `host/DWGC_Host/CMakeLists.txt` | 约 10 行 | Qt6 Widgets + Network，C++17，固定 Ninja 生成器 |

### 2.2 类结构（基线）

| 类型 | 职责 | 关键成员 |
| --- | --- | --- |
| `struct Packet` | 与固件逐字节对齐的数据报文 | `#pragma pack(1)` + `static_assert(sizeof == 16)` |
| `struct Heartbeat` | 与固件逐字节对齐的心跳报文（magic `0xA6`） | `static_assert(sizeof == 16)` |
| `struct Sample` | 一个绘图数据点 | 四轴、扳机、seq、buttons、相对时间戳 |
| `class TracePlot : QWidget` | 5 条 lane 的波形绘制 | `push()`、`clear()`、`setWindowSec()`、`drawLane()` |
| `class HostWindow : QWidget` | 界面、数据源切换、统计、链路状态 | `drainUdp()`、`tickCsv()`、`tickDemo()`、`tickLink()`、`accept()`、`switchSource()` |

五条 lane：LX / LY / RX / RY（量程 ±2100）、T（量程 ±1100，双向）。

**ack 回发（M15 的前提）**：`drainUdp()` 每收到一个心跳（`0xA6`）就 `writeDatagram` 回 2 字节 `{0xA7,0x01}` 到发送方地址/端口。发送方信息通过 `receiveDatagram()` 的 `QNetworkDatagram` 取——`QUdpSocket` 没有 `pendingDatagramSenderAddress()` 这个方法，那样写编译不过。`tickLink()` 每 250 ms 按「心跳超 300 ms 即断链」刷新状态栏，判据与固件保持一致。

### 2.3 三种数据源

| 模式 | 触发 | 用途 |
| --- | --- | --- |
| UDP 4210 | 实时收包 | 板子实跑，统计丢包与抖动 |
| CSV 回放 | 读固件导出的 CSV，按 20 ms/行重放 | 无硬件时复现问题、验收出图 |
| 演示 | 定时器合成正弦 + 噪声 | 先把界面和统计跑通 |

### 2.4 构建

```powershell
cmake -S D:\DWGC\host\DWGC_Host -B D:\DWGC\host\DWGC_Host\build -G Ninja `
      -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH=D:/Qt/6.10.3/mingw_64
cmake --build D:\DWGC\host\DWGC_Host\build
D:\DWGC\host\DWGC_Host\build\DWGC_Host.exe        # 监听 UDP 4210
D:\DWGC\host\DWGC_Host\build\DWGC_Host.exe demo.csv
```

---

## 2.5 Android / QML 手机端（M32）

- 目录 `android/DWGC_Mobile`，Qt 6.10.3 + CMake；`main.cpp` 注册 `UdpClient` 为 QML 上下文属性 `link`。
- `udpclient.h/.cpp`：绑定本机 4210，解析 `0xA5`（16 B 数据）/`0xA6`（16 B 心跳）/`0xA9`（8 B 参数应答），心跳回 `0xA7`，参数请求 `0xA8`；`QElapsedTimer` 记 RTT，`QTimer` 每秒保活、每 5 s 全量刷新。**v0.1.2**：0xA5 轴值通知合并到 40 ms 单次定时（≤25 Hz）、0xA6 仅 mode/rail 变化才发通知；**v0.1.3**：记下写档案请求 seq（`m_profWriteSeq`），只有匹配的 `field=4` 回包才 `refresh()`；**v0.1.4**：`Main.qml` 在拖动/有待写入值 `dzPending` 时不被 5 s 回读覆盖滑条，点“应用”先清 pending 再写；**v0.1.5/v0.1.6**：`udpclient` 增加 50 ms 独立看门狗 `onWatchdog()`（阈值 1.2 s），状态翻转 `qInfo` 打 `DWGC_STATE GREEN/RED <epoch_ms>`。
- `Main.qml`：竖屏单列滚动，左右摇杆圆盘、扳机条、死区滑条、模式三段按钮、四套档案按钮、日志；`Component.onCompleted` 自动向 `192.168.4.1` 握手。v0.1.2 删掉摇杆圆点的 `Behavior on x/y` 动画、死区滑条改 `syncFromDevice()` 显式同步、切档案成功后自动重读。
- `main.cpp`：v0.1.2 起在 Android 上给窗口加 `FLAG_KEEP_SCREEN_ON`；v0.1.1 起连接卡带 RTT 统计行 `n / min / P50 / P95 / max` 与「清零」「导出」。
- 构建/签名/使用细节见 `android/README.md`；当前产物 `android/dist/DWGC_Mobile_v0.1.6.apk`（arm64-v8a，debug 证书，versionName 0.1.6 / versionCode 7）；历史包 v0.1.0—v0.1.5 保留在同目录。

---

## 3 变更流水

> 倒序排列，最新的在最前。每条格式固定：平台 → 文件位置 → 改前 → 改后 → 原因 → 影响 → 验证。

### 2026-12-17 晚　固件 **v0.9.48**：串口 `C`/`S` 恢复能力 + App **v0.1.6**（含 T11③ 实测收尾）

- **平台**：Arduino / ESP32-S3 固件（`firmware/DWGC_Joystick/`）+ Android App（`android/DWGC_Mobile/`）。
- **文件与位置**：`config.h` `FW_VERSION "v0.9.48"` / `FW_VER_NUM 948`、`WIFI_CHANNEL 11`、`ONENET_ENABLE` 默认 0；`DWGC_Joystick.ino` 新增 `profileClear()` / `profileReseedDefaults()` 与串口大写 `C`/`S` 分支；`android/DWGC_Mobile/Main.qml`、`udpclient.h`、`udpclient.cpp`、`CMakeLists.txt`。
- **改前**：清空当前槽或恢复四套预设只能重新烧录/整片擦 NVS；App 滑条拖动后被 5 s 参数回读无条件拉回；断链变红最坏 2.0—2.5 s 才发生且没有精确状态日志。
- **改后**：
  - 固件 `C`：清空当前选中的档案槽（先 `1..4` 选目标）并落盘，槽位变 `empty`；`S`：把 p1—p4 恢复为四套出厂差异化预设（竞速 60 / 精准 90 / 格斗 105 / 自定义 75，均双模 mode=0）。另含 v0.9.46 `ONENET_ENABLE` 默认 0（纯 AP 验收固件）与 v0.9.47 固定 ch11（ch13/ch1 实测扫不到）。
  - App v0.1.4：按住滑条或 `dzPending` 时不覆盖本地值，点“应用”先清 pending 再写；切档案清 pending 并同步。v0.1.5：50 ms 独立 `m_watch` 看门狗（阈值 1.3 s）；v0.1.6：阈值 1.2 s，并在 `setConnected()` 翻转时输出 `DWGC_STATE GREEN/RED <epoch_ms>`。
- **原因**：T11③ 需要先清空 p3 验证空档案拒绝、测完恢复四套；滑条回弹会让“拖到 120 mV→应用”不可操作；看门狗需满足手册 1.5 s 变红。
- **验证**：固件 bin `_build_v0946/DWGC_Joystick_v0948.bin` 1,034,384 B，SHA256 `CE78DBB991902B9900105ADEC55A33092BC92D571D1FFAEB80557A8CCAE2222D`，已烧板；APK `android/dist/DWGC_Mobile_v0.1.6.apk`（versionCode 7）已安装。T11③ 实测：死区写 120 mV 回读 `p2 seq=4 dz=120`；HID `mode=1`；档案 2 `current=2`；断电重启后 `current=2 p2 seq=6 dz=120 mode=0` 保留；断电到 App 变红 **1.169 s**（最后串口帧 20:46:29.400 → `DWGC_STATE RED` 1797511590569=20:46:30.569）；切移动数据后 20:49:36.518 变红，重连 `DWGC-AP` 后 20:49:51.517 自动恢复；空档案 3 返回 `参数4 被拒绝（code=3）` 且参数不动；测后 `S` 恢复四套预设并回档案 2。证据 `_t/m32_param_20261217_2001.log`、`_t/m32_param_20261217_2001/T11③_验收记录.md`、`logcat_red.log`、同目录截图。

### 2026-12-17 下午　固件 **v0.9.46 / v0.9.47**：`ONENET_ENABLE` 默认关 + 固定 ch11

- **平台**：Arduino / ESP32-S3 固件 `firmware/DWGC_Joystick/config.h`。
- **改前**：`ONENET_ENABLE` 默认 1（APSTA 下 AP 信道跟随所连热点，破坏验收固件固定信道口径）；`WIFI_CHANNEL` 曾在 ch11/ch1/ch13 间试验。
- **改后**：v0.9.46 起 `#ifndef ONENET_ENABLE` 默认 **0**，需要 M33 云端测试时显式 `-DONENET_ENABLE=1`；v0.9.47 固定 `WIFI_CHANNEL 11`（实测 ch13 手机和电脑均扫不到 `DWGC-AP`，ch1 也出现手机扫不到）。
- **验证**：`config.h` 回读与串口 `w` 输出 `softap=1 ch=11 mode=2 txp=44 ps=0`；v0.9.48 基于该基线编译烧录。
### 2026-12-17 中午　固件 **v0.9.45**：四套档案差异化出厂预设（竞速/精准/格斗/自定义）

- **平台**：Arduino / ESP32-S3 固件（`firmware/DWGC_Joystick/`）。
- **文件与位置**：`config.h` `FW_VERSION`/`FW_VER_NUM`、新增 `PROFILE_KEY_SEED`(`"profv"`)/`PROFILE_SEED_VER 1`；`DWGC_Joystick.ino` 头部与 OLED/串口横幅 4 处版本串、`profileList()` 后新增 `ProfilePreset kProfilePresets[4]` 与 `profileSeedDefaultsIfNeeded()`、`setup()` 在 `zeroBaseSnapshot()` 后调用灌入并应用当前套。
- **改前**：四套档案只有死区分档（75/90/105/116），`knee=0.30/gain=0.15`、`mode=0` 全部相同，切换档案手感几乎一样；p2 还被 T11 测试改成 `dz=120/mode=1(HID)` 的脏值。
- **改后**：
  | 档案 | 死区 | knee | gain | mode | 曲线含义 |
  | --- | ---: | ---: | ---: | ---: | --- |
  | p1 竞速 | 60 mV | 0.40 | 0.30 | 0 双模 | 内圈斜率 0.75、外圈 1.17，转向直接 |
  | p2 精准 | 90 mV | 0.45 | 0.15 | 0 双模 | 内圈 0.33 细调、外圈 1.55 快速甩枪 |
  | p3 格斗 | 105 mV | 0.25 | 0.25 | 0 双模 | 去死区后严格线性（内外斜率均 1.0） |
  | p4 自定义 | 75 mV | 0.30 | 0.15 | 0 双模 | 编译期默认曲线，留给 App 微调 |
- **原因**：原四套只是死区数字不同，玩法上区分不出来；用户要求“完善 4 套档案”。`ParamBlob` 92 B 布局与云端 `cfg_p1..p4` 协议完全不动，只改写入的字段值；新增 `profv` 标记实现**一次性灌入**，以后用户通过 App 改过的档案不会被后续上电覆盖（修改预设时递增 `PROFILE_SEED_VER` 可再次刷新）。
- **影响**：首次烧 v0.9.45 上电会重写 p1..p4 四槽并同步当前套（同时清掉测试遗留的 120 mV/HID）；四套统一 `OUT_BOTH` 双模，避免切到 HID-only 后手机 App 断遥测。
- **验证**：`arduino-cli` 编译通过，**Sketch 1,179,401 B / 89%、RAM 100,164 B / 30%**；产物 `_build_v0943/DWGC_Joystick_v0945.bin`（1,179,648 B，SHA256 `3133096A3F588FF9B5274B41DB72D191DA648091ED9EC5654AF8540CF9CE82F4`）；COM15 烧录 `Hash of data verified`（`_t/flash_v0945.log`）；串口 `P` 回读四套 `seq=1`、参数与该表一致，逐套 `1..4` 切换回显正常（`_t/profiles_v0945_switch.log`），最后停在 p2 精准。

### 2026-12-16 傍晚　固件 **v0.9.42**：AP 信道 ch11 → ch1（+ T11 第 5 轮实测 P95 28 ms）

- **平台**：Arduino / ESP32-S3 固件（`firmware/DWGC_Joystick/`）。
- **文件与位置**：`config.h` 第 151 行 `WIFI_CHANNEL`、第 197–198 行 `FW_VERSION`/`FW_VER_NUM`；`DWGC_Joystick.ino` 头部第 2 行、`oledBegin()`/`oledDraw()`/`setup()` 横幅（4 处版本串）。
- **改前**：
  ```c
  #define WIFI_CHANNEL 11        // 12-11 实测 ch1 有 6 个强 AP、ch11 只有 2 个
  #define FW_VERSION   "v0.9.41"
  #define FW_VER_NUM   941
  ```
- **改后**：
  ```c
  #define WIFI_CHANNEL 1         // 12-16 手机实测扫描：ch11 有同频强 AP CQUST-T(-42 dBm) 与本机(-41)几乎同强……
  #define FW_VERSION   "v0.9.42"
  #define FW_VER_NUM   942
  ```
- **原因**：12-16 下午用手机扫周边，ch11 上出现同为强信号的 `CQUST-T`（−42 dBm），与本机 AP（−41 dBm）几乎同强 → 手机侧重传 6000+、心跳 ack 大量超时，0xA8/0xA9 往返被拖到数百 ms；ch1 当时只有 −81 dBm 的弱 AP。12-11 选 ch11 的依据（ch1 六个强 AP、ch11 仅两个）是那一晚的现场，已不成立。
- **影响**：所有信道敏感的口径同步改为 ch1——`项目配置指令.md` §4、`docs/测试手册.md` T11 前置、`README.md` §7；M2/M14 的结论是 ch11 下测的，报告引用时须注明当时信道。报文、引脚、量程零改动。
- **验证**：arduino-cli 编译通过 **Sketch 1,177,545 B / 89%、RAM 100,140 B / 30%**（`_audit/build_v0942.log`；产物 `firmware/_build_v0942/DWGC_Joystick_v0942.bin`，bin 1,177,792 B，内含 `v0.9.42`、不含 `vibe: level zeroed`/`gyro bias`，说明该版只有信道与版本号改动）；已烧板并在 **19:07** 用 App 导出第 5 轮 RTT `_t/m32_rtt_20261216_run5_ch1.csv`（197 样本 / 约 200 s）：**min 4 / P50 11 / P95 28 / max 43 ms，≤100 ms 197/197（100%）**，截图 `_t/m32_screenshot_20261216_v0942_ch1.png` 显示 `v9.42 · 3.25 V · 双模 · RTT n=198 min 4 P50 11 P95 28 max 43 ms`——T11 的 RTT 判据（100 样本 P95 ≤200 ms）首次通过。

### 2026-12-16 下午　固件 **v0.9.41**：WiFi 发射功率限到 11 dBm（防 USB 集线器 5 V 被拉塌）

- **平台**：Arduino / ESP32-S3 固件（`firmware/DWGC_Joystick/`）。
- **文件与位置**：`DWGC_Joystick.ino` `setup()` 的 `WiFi.mode(WIFI_AP)` 与 `WiFi.softAP(...)` 之间；串口 `w` 重试分支同样两行；版本串 4 处。
- **改前**：
  ```c
  WiFi.mode(WIFI_AP);
  bool apOk = WiFi.softAP(WIFI_SSID, WIFI_PASS, WIFI_CHANNEL, 0, WIFI_MAX_CONN);
  // 串口 w：bool ok = WiFi.softAP(...);（不降功率）
  ```
- **改后**：
  ```c
  WiFi.mode(WIFI_AP);
  WiFi.setTxPower(WIFI_POWER_11dBm);   // v0.9.41：峰值约 200 mA（20 dBm 约 350 mA）
  bool apOk = WiFi.softAP(...);
  // 串口 w：WiFi.mode(WIFI_AP); WiFi.setTxPower(WIFI_POWER_11dBm); bool ok = WiFi.softAP(...);
  ```
- **原因**：20 dBm 满功率发射峰值约 350 mA，板子与手机充电共用一个 USB 根集线器时把 5 V 拉塌，现象是 `softAP=1` 但一个信标都不发 / 板子复位掉进 ROM。11 dBm 峰值约 200 mA；5 m 路径损耗约 66 dB、接收灵敏度 −90 dBm，仍有约 35 dB 余量。
- **影响**：`项目配置指令.md` §4 新增 WiFi 发射功率一行；与 12-07「撤销限功率」的口径要分开写（12-07 是单板 USB 供电复跑 10 min 无复位；12-16 是共用集线器带载）。M14 的丢包数字不受影响（是 20 dBm 下测的）；交付固件是否保留 11 dBm 待拍板。
- **验证**：编译通过 **Sketch 1,177,545 B / 89%、RAM 100,140 B / 30%**（`_audit/build_v0941.log`；`firmware/_build_v0941/DWGC_Joystick_v0941.bin`，bin 含 `v0.9.41`）；17:28 后烧板，此后 AP 正常发信标、手机可连可测（19:07 run5、20:15—21:11 boot/冷启动测试均在 v0.9.41→v0.9.42 上完成）。限功率前后的 AP 稳定性对照未单独留数据，属「已生效、未量化」。

### 2026-12-16 夜　固件 **v0.9.43（已烧板，12-16 深夜）**：体感陀螺零偏校准 + 水平零位 `Y` + T10 实测

- **平台**：Arduino / ESP32-S3 固件（`firmware/DWGC_Joystick/`）。
- **文件与位置**：`DWGC_Joystick.ino` 全局区 `g_vPitchOfs/g_vRollOfs`、`g_vGxOfs/g_vGyOfs/g_vGzOfs`；`vibeBegin()` 末尾；`vibeUpdate()` 陀螺换算 / 饱和判定 / 输出处；新增 `vibeZeroLevel()`；`vibePrint()`；`loop()` 串口分支新增大写 `Y`；版本串四处同步 v0.9.43（`.ino` 头注释、OLED 两处、串口横幅）；`config.h` 第 197–198 行 `FW_VERSION "v0.9.43"` / `FW_VER_NUM 943`。
- **改前**：
  ```c
  g_vGx = gx / kG;  g_vGy = gy / kG;  g_vGz = gz / kG;          // 不减零偏
  if (g_vPitch > VIBE_TILT_MAX || ... ) g_vStat |= 0x01;       // 直接拿滤波角判饱和
  float pf = g_vPitch, rf = g_vRoll;                           // 直接输出
  // 没有水平零位标定，没有 Y 命令
  ```
- **改后**：
  ```c
  g_vGx = gx / kG - g_vGxOfs;  ...                             // 减开机静止零偏（50 次均值）
  float dp = g_vPitch - g_vPitchOfs, dr = g_vRoll - g_vRollOfs;
  if (dp > VIBE_TILT_MAX || ... ) g_vStat |= 0x01;             // 用相对零位的角判饱和
  float pf = g_vPitch - g_vPitchOfs, rf = g_vRoll - g_vRollOfs;
  static bool vibeZeroLevel();   // 平放按 Y：20 次读数平均记作 0°，互补滤波状态同步落到新零位
  ```
- **原因**：12-16 晚 T10 抓到的 `0xAA` 帧里，模块平放静止时 pitch/roll 读出 −8 / +14°（`_t/vibe.csv` 首条 `aaf80e010000`），且开机陀螺零偏 4—5 °/s 经 α=0.02 互补滤波折成约 2° 的稳态 roll 偏置——不校零位的话「水平不动」显示的不是 0°。陀螺零偏每次开机重校（50 次静止均值），水平零位由用户平放按 `Y` 标一次。
- **影响**：`0xAA` 帧格式不变（仍是 6 B：pitch/roll int8、omega uint8、status 低两位饱和/甩动）；新增串口命令 `Y`（`项目配置指令.md` §4 串口表、`docs/串口指令手册.md`）；`y`（`vibePrint()`）打印多一段 `ofs=…/…`，pitch/roll 已减零位。
- **验证**：版本串四处统一 v0.9.43 后增量重编通过：`firmware/_build_v0943/DWGC_Joystick_v0943.bin` **1,178,928 B**（Sketch 1,178,673 B / 89%、RAM 100,164 B / 30%，SHA256 `7DE7E313C6367E79E96413CC313EFBC78D49199049373FF3584A4DD5DE365A71`）。12-16 深夜用户按 BOOT+RST 进下载模式（`USB 串行设备 (COM15)`），`esptool --chip esp32s3 --port COM15 --baud 921600 --before no_reset --after watchdog-reset write-flash 0x10000 …v0943.bin`：`Wrote 1178928 bytes (759046 compressed) ... in 8.3 seconds (1141.8 kbit/s)`、`Hash of data verified`；`--after watchdog-reset` 后回应用口 COM16，串口 daemon 重启，`y` 输出 `ofs=0.0/0.0`。**T10 实测（`_t/t10_vibe_y_20261216.log`）**：平放 `pitch=-1.2° / roll=+0.4°`、`g=-0.2/-0.4/-0.2 dps`、`|w|=0.5`（±2° 内）；X 箭头朝正下方立起 5 次：`pitch=-89.3/-89.3/-89.2/-89.2/-89.3°`、`roll=116.7…121.0°`、`|w|=1.1~2.4`（误差 0.7~0.8°，通过；近竖直 roll 为病态角只看 pitch）；平放按 `Y` 得 `ofs=-2.5/+0.8`，`y` 回读 `pitch 0.1~0.5° / roll -0.2~0.1°`（仅 RAM，重启清零）。**使用注意**：开机静止 50 次均值校陀螺零偏，上电时若挪动会学到残余 3~4 dps，把 pitch 拉偏约 1.5°；做绝对 −90° 检查前先 `p` 重启清 `Y` 偏置。`0xAA` 抓包证据见 `_t/vibe.csv`（70.2 s 活动段）：419 AA / 4243 A5 = 10.13:1，AA 均 6 B、pitch/roll ±30° 饱和、最小非零 6°、ω max 220°/s、status 计数 0:218/1:106/2:37/3:58；单机收包 5.97 fps 是同期 A5 也只收 65% 的 PC 无线丢包，绝对 10 帧/s 待电脑固定 WLAN 后复抓。

### 2026-12-16 中午　固件 **v0.9.40** + 手机端 **APK v0.1.3**：修自激刷新循环与扳机跨度被学小

- **为什么做**：第三轮真机 CSV（`_t/m32_rtt_20261216_run3.csv`，518 样本，P50 50 / P95 775 / max 2116 ms）仍未达 T11；用户反馈四套档案实时输入都能跟手但仍有延迟，且扳机轻推一点就跳 ±1000/−1000。
- **固件 v0.9.40**（`config.h` 加 `TRIG_SPAN_MIN_MV/MAX_MV`；`DWGC_Joystick.ino` `applyExtremes` / `applyBlob` / `v` 命令）：
  1. `applyExtremes()` 采纳扳机单侧跨度的门槛由「>50 mV」提高到实测 ∈[0.9×标称 1305, 2×标称 2900] mV；未达只保留原值并打印 `kept: sweep not full`。原因：上电以来只轻推过（或扳机零漂几十 mV）就按 `c`，跨度被学成几十~几百 mV，之后 `js_trigger_out` 的 `t=(d−70)/(span−70)` 立刻饱和；且 `saveParams`/`profileSave` 把它写进当前值与四套档案，四套全中。
  2. `applyBlob()` 读到越界跨度回退标称 1450 并回写（`persist=true` 时 `saveParams()`），旧档与四套档案切一次自动治愈一次。
  3. `v` 命令新增 `# trig cal: center=… span-=… span+=… dead=… invert=… (nominal 1450/1450)`。
  4. 版本号 `FW_VERSION "v0.9.40"`、`FW_VER_NUM 940`，4 处横幅同步。编译 **1,177,349 B / 89%**、RAM 100,140 B / 30%，产物 `firmware/_build_v0940/DWGC_Joystick_v0940.bin`（1,177,600 B，SHA256 `9FA676C75D48830969DB4F0FECBD4BA6C1054FBC03B94D885B767E58A674257D`）。
- **App v0.1.3**（`udpclient.h/.cpp`、`CMakeLists.txt`）：`setProfile()` 写档案时记下该请求 seq（`m_profWriteSeq`），`handleAckRsp()` 只在 `field=4` 且 seq 匹配这次写请求时才 `refresh()`。修前对**任何** `field=4` 的 0xA9 回包（含每 5 s 定时全量读的回包）都 refresh()，而 refresh() 又读 field=4 → 读→refresh→读 自激循环；CSV 里 0.1 s 内挤 20+ 样本、RTT 6—29 ms 的簇即此。版本 0.1.3 / versionCode 4，产物 `android/dist/DWGC_Mobile_v0.1.3.apk`（55,513,574 B，SHA256 `58DAA35FE4D4C8DAF9A21D92F92FE5A653AEBB1473B25861B0531752CFBC2302`）。
- **验证**：固件 arduino-cli 编译通过；APK 已签并核对 versionName 0.1.3 / versionCode 4。真机回归待用户烧 v0.9.40 + 装 v0.1.3 后按 T11 复测。

### 2026-12-16 上午　固件 **v0.9.39** + 手机端 **APK v0.1.2**：档案内改参持久化、界面卡顿与死区显示修复

- **为什么做**：真机上三项反馈 + 一份 401 样本的 `m32_rtt.csv`（`_t/m32_rtt_20261216_run1.csv`：min 16 / P50 262 / P95 1335 / max 22123 ms，≤100 ms 仅 58/401）。App 交互明显发滞、死区显示不对、切到「4 自定义」后死区改了不生效；RTT 被抬高的主因是 App GUI 线程被 100 Hz 通知拖住以及熄屏后系统冻结计时器。
- **固件 v0.9.39**（`DWGC_Joystick.ino` `handleParamReq`）：写 `field=1`（死区）/`field=2`（输出模式）在 `saveParams()` 之后，若当前处于命名档案（`g_profType` 1..4）追加 `profileSave(g_profType)`，修改回写该档案槽；未归档（0）只改当前值。修前只落 A/B 当前值，切走再切回旧值把修改盖掉。版本号 `FW_VERSION "v0.9.39"`、`FW_VER_NUM 939`，4 处横幅同步。编译 **1,176,777 B / 89%**、RAM 100,140 B / 30%，产物 `firmware/_build_v0939/DWGC_Joystick_v0939.bin`（1,177,024 B，SHA256 `60A85D05…DBFC`）。
- **App v0.1.2**（`android/DWGC_Mobile`）：
  1. `udpclient.h/.cpp`：加 `m_axesTimer`（40 ms 单次）合并 0xA5 轴值通知，最多 25 Hz；0xA6 心跳仅 mode/rail 变化时才发 `paramsChanged`；`onPoll` 等待文案改为提示先动摇杆/按键；`handleAckRsp` 收到档案切换成功（`field=4,result=0`）后自动 `refresh()` 重读死区/模式（0xA9 只回套号）。
  2. `Main.qml`：删除摇杆圆点上的 `Behavior on x/y`（每 10 ms 重启动画）；死区 Slider 不再用 `value: link.deadzone` 绑定（拖动即断，导致切档案后不刷新），改 `syncFromDevice()` 显式同步 + `Connections.onParamsChanged`；死区标签直接绑定 `dz.value`；加「10–400 mV」范围提示与「应用」置灰（`dzPending` 未改动或未连接时不可点）。
  3. `main.cpp`（`Q_OS_ANDROID`）：启动时给 Activity 窗口加 `FLAG_KEEP_SCREEN_ON(0x80)`，测 RTT 时自动亮屏，避免熄屏冻结。
  - 版本 0.1.2 / versionCode 3；产物 `android/dist/DWGC_Mobile_v0.1.2.apk`（55,513,574 B，SHA256 `F6AF05A5B4C9FBDC5ED73F0F206F5EC6D9EA00845CA065455BB06A16F5381E62`）。
- **验证**：APK 已核对 versionName 0.1.2、`getWindow` 与 QML 新元素编入；固件 arduino-cli 编译通过。真机回归待用户安装 v0.1.2 + 烧 v0.9.39 后按 T11 复测。

### 2026-12-15 夜　固件 **v0.9.38** + M32 QML 客户端：0xA8/0xA9 参数协议与手机补发

- **为什么做**：任务书 2(4) 的第三件交付物是手机端 App；用户明确选 **QML**。原固件只把 `0xA5/0xA6` 单播给 `HOST_IP`（192.168.4.2），手机拿不到实时帧，也没有参数读写入口。
- **协议**（`config.h` / `DWGC_Joystick.ino`）：新增 `PARAM_REQ_MAGIC 0xA8` / `PARAM_RSP_MAGIC 0xA9`，8 B 定长，`A8 seq cmd field valL valH 0 0` / `A9 seq field valL valH result 0 0`；`cmd` 0 读 1 写，`field` 1 死区/2 模式/3 供电轨/4 档案/6 版本号，`result` 0 成功/1 无字段/2 越界/3 空档案。
- **补发**：接收循环里记 `g_peerIp/g_peerPort/g_peerMs`（任意客户端包都刷新，5 s 有效）；`udpSendTelemetry()` 先发 `HOST_IP`，若 peer 不是同一个地址再补一份。手机与电脑上位机可同时在线，互不抢链路。
- **写入语义**：死区/模式写后调 `saveParams()` 落 NVS；切档案调 `profileLoad()`，空槽返回 3 且只改目标套、不动参数（沿用 v0.9.34 的语义）。
- **版本号**：`FW_VERSION "v0.9.38"`、`FW_VER_NUM 938`（手机端 `field=6` 直接显示 v0.9.38）。
- **编译**：**1,176,749 B / 89%**、RAM **100,140 B / 30%**；产物 `firmware/_build_v0938/DWGC_Joystick_v0938.bin`。
- **Android**：`android/DWGC_Mobile` 新增，arm64 APK 55.5 MB；x86_64 模拟器已启动验证（Qt 插件加载、QML 首帧、进程存活），**真机与板上 v0.9.38 的端到端联调尚未做**。

### 2026-12-15 傍晚　固件 **v0.9.35 / v0.9.36 / v0.9.37**：OTA 升级与异常回退（任务书 2(4) 下半段，全链路实测通过）

- **为什么做**：任务书 2(4) 要「保存多套配置与**升级包**，支持换机恢复与**升级异常回退**」。多套 12-15 下午已落地，升级包这半边此前只有口径、没有代码。
- **物模型新增 5 条**：`ota_url`(string/256/rw)、`ota_size`(int32/rw)、`ota_crc`(string/16/rw，十进制)、`ota_cmd`(int32/rw，写 1 触发)、`ota_state`(string/64/r)。整份可导入文件 `docs/OneNET物模型_v0935.json`。
- **固件实现**（`DWGC_Joystick.ino`）：
  - 新增 `onenetFindNum()`（取数字，兼容 `123` 与 `{"value":123}`）。
  - OTA 跑在 `xTaskCreatePinnedToCore` 起的独立任务里（栈 8 KB），**主循环与 200 Hz 采样不受影响**；`ota_state` 由 loop 侧统一上报（PubSubClient 非线程安全，不在任务里直接 publish）。
  - 流程：`HTTPClient.GET` → `Update.begin(expect)` → 分块 `Update.write` 边收边算 `esp_rom_crc32_le` → 长度/CRC 任一不符就 `Update.abort()`，**不碰启动分区**；全对才 `Update.end(true)` 置启动分区并重启。
  - 新增串口 `R`：把启动分区切到另一个 app 槽再重启（先读该槽首字节，非 `0xE9` 就拒绝，避免把砖切进去）。
  - `i` 补打 `sta=<IP>(<status>) mqtt=<0/1>`——原来只打 `softAPIP()`（恒 192.168.4.1），12-15 因此误判过一次"没联网"。
- **编译**：v0.9.35 **1,175,673 B / 89%**、RAM 100,108 B / 30%。比 v0.9.34 多约 130 KB——`HTTPClient.h` 把 TLS 相关目标文件也链进来了，即使只用 `http://`。槽容量 1,310,720 B，仍余 135 KB。v0.9.36 / v0.9.37 仅版本号不同，体积一致。
- **升级包托管**：OneNET 个人版没有文件存储，bin 放在**电脑上的静态 HTTP 服务**（`python -m http.server 8000 --directory D:\DWGC\_ota`），云端只存 URL/大小/CRC 元信息。报告须如实写这一点，不能写"升级包存在平台上"。
- **实测三段（全部通过）**：
  1. **正常升级** v0.9.35 → v0.9.36：API 下发 `ota_url=http://10.77.105.155:8000/DWGC_v0936.bin`、`ota_size=1175920`、`ota_crc=262299661`、`ota_cmd=1`，串口打出 `# ota: ok, rebooting`，重启后平台 `fw_ver=v0.9.36`、`ota_state=ok, rebooting`，**`cfg_type` 仍是 p1-竞速**（OTA 不动 NVS，四套档案与标定全保留）。
  2. **CRC 不符**（把 `ota_crc` 写成 12345）：串口 `# ota: crc 0FA2600D!=00003039`，**不重启、版本仍 v0.9.36**，`ota_state` 停在这句错误信息上——这就是"升级异常回退"的自动那一半。
  3. **手动回退**：在 v0.9.37 上串口按 `R` → 启动分区切回上一槽 → 重启后 `fw_ver=v0.9.36`，`cfg_type` 依旧 p1-竞速。
- **两个坑（新记）**：①`netsh` 加防火墙放行要管理员权限，普通会话报 `requires elevation`，得 `Start-Process -Verb RunAs` 走 UAC；②`Start-Process -ArgumentList` 传带空格的 `name=DWGC OTA 8000` 会被拆成多个参数、exit=1，要整条拼成一个带引号的字符串。
- **API 可用（重要）**：产品 `ISUd4u5eWs` 的访问密钥已拿到，签名串顺序是 `et\nmethod\nres\nversion`（不是 version 在前），`res=products/ISUd4u5eWs`。查询用 `GET /thingmodel/query-device-property`，下发用 `POST /thingmodel/set-device-property`（body 带 `product_id`/`device_name`/`params`）。12-15 之前那串 `xR+9…` 属于旧产品 `061JZQe2c5`，对新产品质量会报 `invalid authorization`。

### 2026-12-15 下午　固件 **v0.9.33 / v0.9.34**：档案类型 `cfg_type` + 四套只能存一套的缺陷

- **v0.9.33 加类型标签**：物模型新增 `cfg_type`（string/32/r），值 `p1-竞速` / `p2-精准` / `p3-格斗` / `p4-自定义` / `未归档`，回答“云端那条 `cfg_archive` 到底是哪一套”。机内新增 NVS 键 `ptype`（0..4），与 `pidx` 分开：`pidx` 是 `W` 的落点（只能 1..4），`ptype` 是来源（0 = 空板自动标定 / 云端下发恢复）。切套、存档刷新 `ptype`，云端下发档案时置 0。开机 prof 行变成 `# prof: active=1 of 4 type=p1-竞速`，`E`/`F` 都带 `cfg_type`。
- **v0.9.34 修设计缺陷（实测发现）**：`W` 只往 `g_profIdx` 存，而 `g_profIdx` 只能靠 `1`–`4` 改；`1`–`4` 撞空槽时原来是直接拒绝、不改套号——于是 p2..p4 永远没有入口，**四套实际只能存一套**。改为：空槽把该槽设成“目标套”（参数一动不动），接着 `W` 就能存进去。
- **编译**：v0.9.33 1,045,421 B / 79%、RAM 98,804 B / 30%；v0.9.34 1,045,501 B / 79%、RAM 同上（只多 80 B）。
- **烧录**：v0.9.33 走 ROM 口 COM15 `--before no_reset`；v0.9.34 同口 + **`--after watchdog-reset`**——这条是本轮新发现，烧完用看门狗复位能直接进应用，**不用再手按 RST**（原生 USB 不受 RTS 控制，`hard-reset` 与 `esptool run` 都无效，只有 watchdog 这条路通）。
- **实测（12-15 下午，四套这次真存满了）**：`W`→p1 `dz=75`；`2` 撞空槽打出“已设为目标套”→ `+` → `W` → p2 `dz=90`；同法 p3 `dz=105`、p4 `dz=116`；`P` 四行俱在、`<= current` 落在 4 上，`1` 切回 p1 后 `# prof: switched to 1 (seq=1 crc=51B2) dz=75`。`E` → `export sent, **310 B**, seq=7` → `ack in **162 ms** code 200`；`F` → `F export **4 set(s), 923 B**` → `ack in **646 ms** code 200`。平台回 200 说明 `cfg_type`、`cfg_p1..p4` 这几个标识符都已被物模型接受（不认识的标识符会报错）。
- **顺带发现的口径问题**：`i` 打的是 `WiFi.softAPIP()`（恒 `192.168.4.1`），**不反映 STA 有没有连上热点**，容易误判“没联网”。待改：同时打 STA IP 与 MQTT 状态。

### 2026-12-15　固件 **v0.9.32**：云端四套档案（`cfg_p1..cfg_p4`）+ `fw_ver` 补上报 + 多键下发

- **背景**：任务书 2(4) 原文要求「云端配置档案：保存**多套**配置与升级包，支持换机恢复与升级异常回退」。此前云端只有一条 `cfg_archive`（当前生效那套），等于只做了「单套 + 换机恢复」，多套和升级回退都缺。本次先补「多套」。
- **为什么不塞一条属性**：4 套 × 184 hex = 736 字符，超过物模型 string 上限 256，只能拆成 4 条属性。
- **物模型**：新增 `cfg_p1..cfg_p4`（string / 256 / rw），`cfg_archive` 语义不变（仍指"当前生效"）。完整可导入文件 `docs/OneNET物模型_v0932.json`（含 `fw_ver` / `cfg_archive` / `cfg_p1..4` / 事件 `ev_boot`）。
- **固件改动**：
  - `config.h`：`ONENET_BUF_SIZE` 512 → 1400（一条消息要装 `fw_ver` + 最多 4×184 hex ≈ 900 B）；新增 `FW_VERSION "v0.9.32"`。
  - 抽出 `blobAcceptable()`：magic/ver/CRC16/`calSane` 四关统一校验，`onenetWriteBlob()` 与新增的 `onenetWriteProfile()` 共用。
  - 新增 `onenetWriteProfile(n, raw)`：写 `pN` 槽，seq = 原 seq + 1；**不重启**（档案只是备份，串口 `1..4` 才切换）。
  - 新增串口命令 `F`（大写）：把 `p1..p4` 中有效的套一次推到 `cfg_p1..cfg_p4`，空套跳过（不推 184 个 0），同条消息带 `fw_ver`。
  - 新增 `onenetFindStr(rx, key, …)`：兼容 `{"cfg_p1":"hex"}` 与 `{"cfg_p1":{"value":"hex"}}` 两种下发形状；`onenetOnMessage()` 改成逐键解析，一条 set 可同时带 `cfg_archive` 与 4 个 `cfg_pN`，哪个坏只跳哪个。
  - 接收缓冲 `rx[384]` → `rx[1200]`（四套同时下发约 900 B）。
  - 两条上报（`E` 的 `cfg_archive`、`F` 的四套）都带 `fw_ver`——物模型里这个属性建了半个月从没上报过。
- **踩坑（真实）**：函数签名不能写 `ParamBlob &`。Arduino 自动原型插在**首个函数定义之前**，那时 `ParamBlob` 还没声明，会报 `'ParamBlob' was not declared in this scope`；必须像 `applyBlob`/`onenetWriteBlob` 一样用 `void *` 接。语法检查脚本 `%TEMP%\chk5.py` 就是把原型提前插的，先在这里炸出来的。
- **编译**：同 FQBN、复用 `D:\DWGC\_build`。**Sketch 1,044,873 B / 79%**（+1,080 B），RAM **98,716 B / 30%**（+2,392 B，主要是 1400 B 的 `pay` 与 816 B 的 `rx`）。
- **烧录（12-15 10:3x，已通过）**：这次**改走 CH343 的 COM14**（`--before default_reset`），esptool 用 DTR/RTS 自动进下载模式，**不用手按 BOOT/RST**：1,045,120 B / 16.1 s / 520 kbit/s / **Hash verified**。代价是这条路**读不到日志**（COM14 打开 3 s 收到 0 字节，印证早前"只能烧录、无日志"的判断），要看日志还得插原生 USB 的 COM16。
- **待验证**：`F` 的四套导出、多键下发、`fw_ver` 是否上平台。烧录后原生 USB 未枚举（只看到 COM14），需插回 USB 数据线再验。

### 2026-12-15　固件 **v0.9.31**：串口自检三缺陷收口（D8/D9/D10），D7 首次上板

- **背景**：12-15 逐条验完 23 条串口指令（15 条非落盘全过，8 条按用户要求不碰 NVS），过程中暴露三个缺陷（§5 第 38—40 项）。
- **D8** `x` 首行 `el_us` 溢出：命令在主循环里置 `g_stepT0Us`，而采样任务已经取了更早的 `now`，第一拍相减为负、被当成 uint32，实测打出 `4294966514`。改为 `if (el > 0x80000000UL) el = 0;`，只影响自测第一行。
- **D9** `x` 结束无条件 `csvOn = true`：12-15 实测「先 `q` 关、跑完 `x` 又被打开」。改为新增 `g_csvBeforeStep`，进自测前记住原状态、结束时还原；`# step test end (… csv=on/off)` 打实值。12-13 那条教训（忘恢复导致抓包一片空白）仍被这条保住，只是从「强制恢复」变成「按原值还原」。
- **D10** 导出口径改纯落盘值：`fillBlob()` 的四个中位改取 `g_zeroBase[i]`（按 `c`/`z` 标定出来的零点），不再取含本次上电自动零点跟踪量的 `g_cal.off_*`。依据：12-15 同一块板连按两次 `E` 得到 `crc=486E` 与 `crc=0963`，云端快照不可复现；跟踪量本来就是每次上电重新收敛的临时补偿，不该进快照。**这条会改变云端 blob 的语义**，烧完必须按一次 `E` 让云端跟上，此前的 crc 不再可比。
- **D7 首次上板**：12-14 写好的悬空判据（`WHO_AM_I` 读回 0x00/0xFF、配置完再真读 14 B 判全 0/FF）这次才真正编进固件；`y` 应打印悬空判定而不是假的 `mpu6050 ok`。GY-521 仍未采购，验的是「没接模块时能否正确报错」。
- **编译**：arduino-cli 1.6.0（`D:\DWGC\_tools\arduino-cli`）+ core 3.3.10，FQBN `esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=cdc,FlashSize=8M,EraseFlash=none`。**注意选项值不是 `tinyusb`/`Enabled`**：这个 core 里 TinyUSB 写作 `USBMode=default`、CDC 开在启动写作 `CDCOnBoot=cdc`，写 `tinyusb` 会直接报 `invalid value`。**Sketch 1,043,793 B / 79%**（比 v0.9.30 少 111 B），RAM **96,324 B / 29%**（+2 B）。产物 `firmware/_build_v0931_tinyusb/`（bin 1,044,048 B）。
- **工具链两个坑**（新记）：①`arduino-cli` 要 `cmd.exe`，PATH 里缺 `C:\Windows\System32` 就报 `exec: "cmd": executable file not found in %PATH%`；②换一个全新 `--build-path` 会在库探测阶段挂死（`arduino-cli` CPU 停在 8 s 不动、迟迟不出 `.o`），复用一个已存在 `includes.cache` 的构建目录（本例 `D:\DWGC\_build`）就能正常开编，代价是全量重编约 20 min。
- **烧录与验证（12-15 09:5x，已通过）**：走 ROM 下载口 **COM15**（`arduino-cli board list` 里显示为「USB 串行设备」），`esptool --before no_reset write-flash 0x10000`，**1,044,048 B / 7.3 s / Hash verified**；只写 App 区，NVS 与标定未动。四项证据：`y` → `# vibe: not initialised (0x68 …)`（D7 新文案，证明确实跑的是 v0.9.31）；`x` 首行 `STEP,2839,1650,1640`（D8，原 4294966514）、2000 拍 `drop=0`；CSV 关闭状态下跑完 `x` 得 `# step test end (drop=0, csv=off)`（D9）；连按两次 `E` 均 `crc=8253`（D10，且与 NVS 里 `cfgA seq=3` 的 crc 一致）。
- **烧后两点注意**：①原生 USB 口不接 RTS，`esptool --after hard_reset` 按不下去，芯片会停在 ROM 模式（只枚举 COM15），必须手工按一下 RST 才进新固件；②上电头 4 s 内 `v` 会读到五路同时 +150 mV 的假中位，**判中位要等开机 5 s 后**。

### 2026-12-14 深夜　固件升到 **v0.9.30**：体感通道（MPU6050）+ 四套参数档案

**平台**：Arduino / ESP32-S3（`DWGC_Joystick.ino`、`config.h`）

**改前**：只有摇杆/扳机五路模拟量，MPU6050 相关代码 0 行、0xAA 帧不存在；参数只有一套（A/B 两槽互为备份），换玩法只能重新标定或重新烧录

**改后**：
- `config.h`：新增体感段 `VIBE_ENABLE/VIBE_ADDR 0x68/VIBE_HZ 100/VIBE_FRAME_MS 100/VIBE_ALPHA 0.02f/VIBE_TILT_MAX 30/VIBE_TILT_DZ 6/VIBE_FLICK_DPS 120/VIBE_MAGIC 0xAA/VIBE_SIZE 6`；新增档案段 `PROFILE_N 4`、`PROFILE_KEY_IDX "pidx"`
- 体感：`vibeBegin()`（`0x75` 探活 → 退睡、100 Hz 分频、DLPF 44 Hz、陀螺 ±500 °/s、加速度 ±2 g）、`vibeUpdate()`（100 Hz 读 `0x3B` 起 14 B → 互补滤波 α=0.02 → 倾角/合角速度/状态位）、`vibePrint()`；`loop()` 顶部按 100 Hz 节流调用，不阻塞
- 0xAA 帧：6 B = `magic | pitch(int8,°) | roll(int8,°) | ω(uint8, 4 °/s 一格) | status | 保留`，10 帧/s；倾斜 ±30° 外只报饱和、6° 死区、甩动 >120 °/s 置位并保持 300 ms。**不并入 16 B 主帧**（主帧长度是 M18 与上位机的既成约定）
- 体感只在「非待机 + 非 HID 模式 + 有人连着 AP」时发，和主帧的节能判据一致
- 四套档案：`applyBlob()` 从 `loadParams()` 里抽出（上电与切换共用一条赋值路径），新增 `profileKey/profileSave/profileLoad/profileList/profileStoreIdx/profileRestoreIdx`；A/B 两槽仍是"当前生效"的掉电副本（M33 云端托管不改），`p1..p4` 存四套
- 串口：`1..4` 切档案（读 pN → 灌运行时 → 同步成 A/B → 记号码）、`W` 把当前参数存进当前套、`P` 列清单、`y` 体感自检一帧
- **缺陷 D7（12-14 夜，串口通了之后立刻抓到）**：`vibeBegin()` 探活不严 —— 板上**没接** MPU6050，却打出 `# vibe: mpu6050 ok`、`y` 全是 0。根因是 I2C 悬空时 SDA 浮空能假 ACK（OLED 在 12-07 已踩过一次）。改：加两道判据 —— ①`WHO_AM_I` 读回 0x00/0xFF 直接判悬空；②配置完真读 14 B，若全是 0x00 或全是 0xFF 也判悬空。两条任一命中就 `g_vibeOk=false` 并打印原因，不再假装有模块
- **D7 的现场处置（同一晚）**：`z` 重取中位（`cfgA seq=3 crc=8253`），中位从云端恢复的 1758 mV 拉回实测 1611/1613/1624/1588 mV，`adj` 收敛到 ±6 mV。云端档案当时仍是旧值，**23:52 热点连上后已按 `E` 重新导出**：`seq=3 crc=486E`、`248 B`、`ack in 315 ms (code 200)`，云端与实物中位已对齐；规则记下来——**凡 `c`/`z` 重标过中位，都要再按一次 `E`**，否则换机恢复会带回旧中位
- **缺陷 D6（12-14 夜，上板即暴露）**：现象——插原生口后 Windows 只有「USB 输入设备」（手柄），一个 COM 口都没有。**根因（已用 IDE 自己的构建缓存核实，非推测）**：板卡选项被选成 `USBMode=hwcdc`（USB Mode = 硬件 CDC+JTAG），FQBN 原串见 `%TEMP%\arduino-language-server*\build\build.options.json`（23:09 那份）；本项目必须 `USBMode=tinyusb` + `CDCOnBoot=Enabled`，config.h 74—77 行早写明「硬件 CDC+JTAG 模式下 HID 不可用」。**顺带纠正一条误判**：起初把原因归到 `Serial.begin()` 排在 `USB.begin()` 之后，查 core 源码（`USBCDC::USBCDC()` 构造函数里就 `tinyusb_enable_interface(CDC)`）后确认**顺序无关**，该说法作废；顺序保持官方示例写法（功能先注册、`USB.begin()` 最后），并在代码注释里把两个真因写死
- 版本串统一 `v0.9.30`（横幅 + OLED 两处）

**原因**：用户明确要求把「体感、四套配置切换、手机端 M32」三件事都做完；可行性报告 §2.1(8)/§2.3.2/§2.3.3 已按此口径改过，固件必须跟上，否则文档就是空话

**影响**：正式口径按 **tinyusb 模式**那次编译算（`%LOCALAPPDATA%\arduino\sketches\BDB908C9…\`，12-14 23:24）：**`DWGC_Joystick.ino.bin` = 1,043,904 B / 79%**、RAM **96,322 B / 29%**（data 23,386 + bss 72,936）。同一份代码在 `USBMode=hwcdc` 下误编过一次，报 1,048,941 B —— 差值是 HWCDC 类替代 USBCDC 带进来的，**不是功能变大**；hwcdc 那版作废，不写进报告。四套档案只动 `dwgc` 命名空间里的 `p1..p4` + `pidx` 三个新键，`ParamBlob` 92 B 布局**一字未动**，M33 的 184 位 hex 与 CRC 口径全部不变

**验证**：**已用本机 xtensa 工具链做过真语法检查**——直接调用 IDE 的 `esp-x32\2601` 编译器，参数取自 `_build\includes.cache`（同一套 `-D`、`-I`、`@cpp_flags`），`-fsyntax-only` 整文件编译 **0 error**。第二轮改成**先把全部 42 条函数原型提到文件头**再编（复刻 Arduino 的自动原型行为），揪出并修掉一个真错：`applyBlob` 原写法 `const ParamBlob&`，原型提到文件头时 `ParamBlob` 尚未声明，IDE 报 `'ParamBlob' does not name a type`；改为 `const void*` + 函数体内转换（本文件 637 行早有同样的注释），调用处相应传 `&v` / `&b`，复检 0 error。日志 `_audit/syntax_v0930.log`。**体积与链接仍须 IDE Verify**（本机无 arduino-cli）。实测项待上板：`y` 打印 pitch/roll 与静态重力角一致、`1..4` 切换后 `v`/`P` 回读参数变化、`W` 后断电重启仍是该套

**遗留**：MPU6050/GY-521 实物 12-15 晚已购，待接线实测；M32 手机端与 0xA8/0xA9 帧未动

### 2026-12-14 夜　固件**未改版本号**（仍 v0.9.27）：M33 档案云托管（OneNET 属性 `cfg_archive` 承载 184 位 hex）

**平台**：Arduino / ESP32-S3（`DWGC_Joystick.ino`、`config.h`）；PC 侧新增 `tools/blob_decode.py`、`tools/m33_import_probe.ps1`

**改前**：`ONENET_ENABLE` 只有连上 MQTT 上报 `fw_ver` / `ev_boot` 的最小骨架，档案只在本地 NVS 双槽里，「换机恢复」没有通路

**改后**：
- `config.h`：新增 `ONENET_T_POSTREPLY`；`ONENET_PID "ISUd4u5eWs"`、`ONENET_DEVID "DWGC-01"`、`ONENET_STA_SSID/PASS`、`ONENET_POLL_MS 200`、`ONENET_RETRY_MS 5000`、`ONENET_BUF_SIZE 512`；`ONENET_ENABLE` 默认 1，用 `#ifndef` 包裹以便验收固件 `-DONENET_ENABLE=0` 覆盖回纯 AP
- `onenetPublishArchive()`：导出前 `b.seq = max(sA,sB)`、`b.crc = blobCrc(&b)`（**原来只 `fillBlob()`，crc/seq 留 0**）
- 新增 `static bool g_autoCalThisBoot`：`setup()` 里 `!haveCal` 分支置真 → 该次开机不自动上报（否则空板首启的自动标定会覆盖云端真档案）；串口 `E` 分支先清该标记（主动导出即解除限制）；另保留「两槽都无效则不上报」守卫
- 下发解析：`property/set` 的 `params` 值既可能是 `{"value":"…"}` 也可能是纯字符串，两种形状都吃（**平台实际下发的是纯字符串**）
- 导入后 `delay(150)` → `delay(500)`，让 `set_reply` 出得去（否则平台判 `dev replied but timeout`）
- 订阅补 `.../thing/property/set` 与 `.../thing/property/post/reply`；`E`/导出路径加 `t=millis()` 打点（`export start` / `export ack in N ms`）
- 新增串口命令 `E`（大写）导出档案；导入成功后写「较旧槽」、`seq=max+1`、回执、重启

**原因**：M33 要求「档案导出可复用、换机能恢复」；走云端不必再给上位机加一条 UDP 档案帧，也不必让用户自己拷文件

**影响**：固件体积 1,043,733 B / 79%、RAM 96,196 B / 29%。连 OneNET 时是 APSTA，**AP 信道会跟随所连热点**——做 M2/M14 那类信道敏感测试必须用 `-DONENET_ENABLE=0` 回纯 AP 编译

**验证**：导出 `E` → 平台回执 **143 ms**；`esptool erase-region 0x9000 0x5000 --after no_reset` 造空板后上电 → MQTT 在线 5.3 s → 下发 → `imported -> cfgB seq=2 crc=ABEB (92/92 B)`、`import done in 5 ms` → 重启 `stored params loaded (cfgB seq=2) t=313 ms`，**上电到生效 6.9 s**；本地重算 CRC16 与固件写入值一致、其余 84 B 逐字节相同。日志 `_t/m33_import_20261214_215708.log`

**遗留**：版本号没升（M33 改动仍在 `v0.9.27` 名下），计划 12-17—18 与 M32 同批重编时统一升到 v0.9.30；三元组写在 `config.h` 里，若仓库要公开须先抽走

### 2026-12-13 深夜　固件**未改版本**：M29 续航长跑的"关待机"方案，从改固件改为不改固件

**平台**：Arduino / ESP32-S3（`DWGC_Joystick.ino`，最终**净改动 0 行**）；PC 侧新增 `tools/m29_soak.py`

**结论（为什么要记这条）**：一开始打算加一个存 NVS 的 `S`（soak）标志，让板子无视待机/深睡，因为 M29 的 8 h 测试必须**拔掉 USB 换充电宝**，而小写 `s`（不落盘）一断电就失效。写完（g_soak 声明、setup 读 `soak` key、`if (g_idleEn && !g_soak && ...)`、`S` 命令落盘、版本号升 v0.9.28）后**放弃并全部撤回**，改用零成本替代：**胶带按住任一按键**。

**为什么撤回**

| 理由 | 细节 |
|---|---|
| 固件不用动 | 活动判据原文是 `actNow = (ax.buttons != 0) \|\| 任一轴 ≥ ACTIVITY_MIN`，且**连续 3 拍（15 ms）**才刷新 `g_lastActivityMs`（v0.9.22 防尖峰的设计）。按键一直被按住 → 每 5 ms 刷新一次 → 永不待机、永不深睡 |
| 不动交付物 | 加持久 NVS 标志等于给交付固件留一个新开关，忘关就影响 M28/休眠指标；板子上的 v0.9.27 与仓库保持一致，没有"文档写 v0.9.28、实物是 v0.9.27"的风险 |
| 成本 | 改固件要重编重烧 5 min 且要复查 M28；胶带 0 秒 |

**验证**：撤回后逐项核对无残留（`grep -c g_soak` = 0、`soak` 0 处、`v0.9.28` 0 处、`if (g_idleEn && millis() - tIdleChk >= 250)` 已复原），并重新编译通过（`_build_v14`），产物与 `_build_v13c` 同尺寸。

**风险与边界（必须写进报告）**：胶带按住按键属于**测试工装**，不是用户态行为——它只解决"8 h 里怎么不睡"，不能当作"设备不会意外休眠"的证据；休眠/待机指标仍由 M28 单独承担。另：按住按键期间 HID/UDP 的 `btn≠0`，不影响 M29 的功耗判定（按键电流可忽略），但 OLED 不熄屏，功耗略高于真实静置，属**偏保守**方向。

---

### 2026-12-13 晚　固件 v0.9.27：M8 阶跃自测（串口 `x`）+ 编译选项回归 CDC=default

**平台**：Arduino / ESP32-S3（`config.h`、`DWGC_Joystick.ino`）；PC 侧新增 `tools/m8_step_capture.ps1` + `tools/m8_step_analyze.py`

**改了什么**

| 位置 | 改前 | 改后 | 原因 |
| --- | --- | --- | --- |
| `config.h` | 无 | 新增 `STEP_LO_MV 1650` / `STEP_HI_MV 2650` / `STEP_UP_MS 2000` / `STEP_DOWN_MS 6000` / `STEP_TOTAL_MS 10000` | M8 判群延迟，需要一次真阶跃；幅度与 11-30 预研取同一组（1000 mV），才能横向比对首拍百分比 |
| `.ino` 采样回调 | `trackExtremes()` 无条件调用 | 仅非自测时调用；自测期间把 `raw[0]` 覆盖成理想方波后再进 `js_filter_update` | 注入值 2650 mV 会污染极值标定，把"推到边"改成假端点 |
| `.ino` 新增环形缓冲 | 无 | `StepRec g_stepLog[512]` + `g_stepWr/g_stepRd/g_stepDrop`，回调只写、主循环吐 | 回调里禁止打印（会拖慢 5 ms 节拍）；512 深 = 2.5 s 缓冲，实测 `drop=0` |
| `.ino` 主循环 | 无 | 每轮吐 1 条 `STEP,el_us,raw_mv,filt_mv`，**放在发送判据外** | 采样 200 Hz、发送 100 Hz，若跟着发送节拍吐会每轮积 1 条、5 s 撑爆缓冲 |
| `.ino` 自动零点跟踪 | `if (g_autoZeroEn)` | `if (g_autoZeroEn && !g_stepMode)` | 跟踪会挪中位，测到的就是"被补偿过的曲线"，M8 就没意义了 |
| `.ino` 串口命令 | 到 `g` 为止 | 新增 `x`：启动自测，同时关 CSV、10 s 后自动结束并**恢复 CSV** | 关 CSV 忘记恢复会让下一次抓包一片空白（本轮真踩到） |
| 编译 FQBN | 文档记 `CDCOnBoot=cdc` | 实际必须 `CDCOnBoot=default` | `cdc` 时 `Serial` 映射到原生 USB CDC，而板子插的是 CH343 串口，表现为"烧完完全没输出" |

**为什么 23.22 ms 不是这台设备的数**：11-30 预研是 STM32F407 / 100 Hz，α≈0.350，报出的是**时间常数 τ**；S3 是 200 Hz、α=0.5105，τ=7.0 ms、群延迟 4.8 ms。τ 与 Gd 是两个量，混用就会得出"7 ms 和 23 ms 打架"的假冲突。

**验证（12-13，两轮，`_t/w0_m8_step.csv`、`_t/w0_m8_step2.csv`）**

| 指标 | 第 1 轮 | 第 2 轮 | 设计值 |
| --- | --- | --- | --- |
| 采样数 / 间隔 | 2000 / 5.000 ms | 2000 / 5.000 ms | 200 Hz |
| 阶跃幅度 | 1650→2650 mV，1000 mV | 同 | 1000 mV |
| **首拍即达** | **51.00%** | **51.00%** | α=0.5105 |
| τ（ln(1−f) 拟合） | 7.03 ms | 7.04 ms | 7.00 ms |
| τ（下降沿） | 6.98 ms | 6.98 ms | 7.00 ms |
| 群延迟 (1−α)/α·Ts | **4.80 ms** | **4.80 ms** | 4.80 ms |
| 稳态值 | 1.0000 | 1.0000 | 1.0000 |
| 到 90% | 11.49 ms | 11.51 ms | ≈11.5 ms |
| 丢拍 `drop` | 0 | 0 | 0 |

首拍 51.00% 是关键证据：α 实测 0.5100 vs 设计 0.5105，说明**滤波与采样同拍完成、没有多一拍滞后**（11-30 预研首拍 35%、α≈0.35，同一结论）。

**编译体积**：v0.9.27 = **1,031,419 B / 78% Flash、95,088 B / 29% RAM**（`_build_v13c`）。RAM 比 v0.9.26 多约 4 KB，就是阶跃缓冲。

**已知小瑕疵**：`x` 刚按下那一拍，回调可能先取了时间戳、后看到 `g_stepMode=1`，于是写进一条 `el_us ≈ 2^32` 的负回绕行。两轮各出现 1 行 / 2000，分析脚本按 `el > 11 s` 过滤。要根治需在回调里判 `el > STEP_TOTAL_MS` 就丢弃，暂不重烧。

**烧录踩坑（必记）**：CH343 板 DTR→IO0、RTS→EN。`arduino-cli upload` 结束后若不显式把 DTR 拉回 `false`，板子会停在 `boot:0x0 (DOWNLOAD)`，串口只剩 ROM 日志、`waiting for download`。抓包脚本必须先 `DtrEnable=$false; RtsEnable=$false` 再读。

### 2026-12-13 午后　固件 v0.9.26：缺陷 D1 根治（扳机死区 25→70 + 静置自动零点跟踪）

**平台**：Arduino / ESP32-S3（`config.h`、`DWGC_Joystick.ino`）

**文件与位置**：`config.h` 扳机死区与新增长跟踪宏；`.ino` 采样回调的跟踪块、漂移检测基准、串口命令表

| 位置 | 改前 | 改后 |
| --- | --- | --- |
| `config.h` | `#define TRIGGER_DEAD_MV 25` | `#define TRIGGER_DEAD_MV 70`，并新增 `AUTOZERO_EN 1` / `AUTOZERO_QUIET_MS 2000UL` / `AUTOZERO_STEP_MV 1.0f` / `AUTOZERO_MAX_MV 250.0f` |
| `.ino` 采样回调（跟踪） | 无（中位只由 `c`/`z` 写入后固定） | `if (g_autoZeroEn) { ... }`：四轴都在死区内连续 2 s 后，每 100 ms 把中位朝实测值挪 1 mV（10 mV/s），累计不超过 ±250 mV；一有人推（超 2 倍死区）立即清零计时 |
| `.ino` 漂移检测基准 | 与当前中位比 | 改与**标定零点** `g_zeroBase` 比，跟踪量 `g_zeroAdjust` 单列 |
| `.ino` 串口命令 | 到 `f` 为止 | 新增 `g`：切换自动跟踪开关（验证 M24 时必须关） |

**原因**：12-13 静置 30 s 抓包（`_t/w0_m7_run4.csv`）里扳机仍有 1.13% 帧漏出单发尖峰、最大 −43 码 ≈ 85 mV，25 mV 死区盖不住；同时 `v` 直读发现零点在 10 分钟内移动 27—52 mV、跨轮可移动 150 mV，说明**一次性标定留不住**，"松手角色自己走"必然复发。这是两个独立根因（死区太窄 + 零点慢漂），不是"扳机通路本身有问题"。

**影响**：报文、端口、量程、引脚、CSV 列序均不变；`ParamBlob` 与 `PARAM_VERSION` 未动，旧标定继续可用。指标上动到 M5/M7/M9（输出归零与中点偏差）、M23（连续三次 σ 仍偏大，属同源慢漂、未解决）、M24（基准必须分离，否则告警被补偿抹掉）；扳机低端行程损失 70/1426 ≈ 4.9%。

**验证**：编译 1,029,7xx B / 78%（v0.9.26 未单独留档，次日 v0.9.27 记 1,031,419 B / 78%、RAM 95,088 B / 29%）。实测：静置 run6 **30.01 s / 3002 帧 / 100.04 fps，五路 100% 归零、σ=0.00、max=0**；M24 跟踪开/关两轮 600 个心跳 `drift` 零触发、补偿量仅 LX 43 / LY 22 / RX 16 / RY 7 mV；死区那轮用 116 mV（运行时步进后落 NVS），`config.h` 仍是 75 —— 默认值是否改成 116 待用户拍板。

### 2026-12-13 上午　固件 v0.9.25：M15 断线检出提速（300/100 → 200/50）

**平台**：Arduino / ESP32-S3（`config.h`）

**文件与位置**：`config.h` 的 `ACK_TIMEOUT_MS` / `LINK_CHK_MS` / `WIFI_LEGACY_ONLY`

| 位置 | 改前 | 改后 |
| --- | --- | --- |
| `config.h` | `#define ACK_TIMEOUT_MS 300`；`#define LINK_CHK_MS 100` | `#define ACK_TIMEOUT_MS 200`；`#define LINK_CHK_MS 50` |
| `config.h` | `#define WIFI_LEGACY_ONLY 1`（v0.9.24 为 M14 对照打开） | `#define WIFI_LEGACY_ONLY 0` |

**原因**：12-13 实测停 ack 后回中在 10.338 s = **338 ms**，超 M15「≤300 ms」38 ms。根因不是固件反应慢，而是 `300 ms 超时 + 100 ms 轮询量化`叠加，理论最坏 400 ms。改 200/50 后理论最坏 250 ms。同一版把 11b/g 开关关回 0，是为了**把「ack 判据提速」和「11g 对照」分开归因**，免得 M14 一改数字就说不清是哪个变量起的作用。

**影响**：报文、端口、引脚、量程全不变，上位机与脚本零改动。指标动 M15/M16/M17；**副作用是连丢 2 个心跳就判断线，Wi-Fi 抖动可能多算丢包，M14 必须复跑确认**。

**验证**：v0.9.23 与 v0.9.25 两轮对照（`_t/w0_m17.csv`、`_t/w0_m15_run2.csv`）：回中时间 **338 → 212 ms**（余量 88 ms），回中用 1.00 / 1.20 帧，两轮全程 100 fps、`seq` 缺号 0。编译占用 v0.9.25 未单独留档。

### 2026-12-12 夜　固件 v0.9.24：M14 对照实验开关（仅 11b/g）+ 横幅版本号补齐

**平台**：Arduino / ESP32-S3（`config.h`、`DWGC_Joystick.ino`）；PC 侧新增 `tools/run_m14_3rounds.ps1` + `.bat`

**改了什么**

| 位置 | 改前 | 改后 | 原因 |
| --- | --- | --- | --- |
| `config.h` | 无 | 新增 `WIFI_LEGACY_ONLY 1` | 12-11 三轮 5 m 中位 1.00%、12-12 又确认长尾是成串丢包，怀疑 11n 的 A-MPDU 一次校验失败连带补发 5—12 包；需要一个能一键切换的对照开关 |
| `.ino` `setup()`、`w` 命令 | 无 | 抽出 `applyWifiProtocol()`，两条 softAP 路径都调用 | 重开热点会重置协议配置，只改 setup 会让 `w` 重试后悄悄回到 11n |
| 横幅 / OLED | `v0.9.19` | `v0.9.24` | v0.9.20—v0.9.23 只改日志文案没升版，板上跑哪一版无法从横幅判断；这次统一补到 v0.9.24 |
| 新增日志 | — | `# wifi: legacy_only=1 set_protocol=ok\|<错误名>` | 无串口时靠这一行证明本轮的 AP 真的只在 11b/g；没这行数据不能用 |

**为什么只在 AP 侧设协议**：`esp_wifi_set_protocol` 对 `WIFI_IF_AP` 生效，客户端侧由 `AX201` 按对方通告的能力自动降速到 11g，不需要改电脑。100 fps × 16 B ≈ 128 kbps，11g 的 54 Mbps 上限有 400 倍余量，降速率不构成瓶颈。

**验证**：编译 **1,024,455 B / 78%、RAM 90,992 B / 27%**。**尚未烧录、尚未实跑**——本次只备料。

**配套脚本 `tools/run_m14_3rounds.ps1`**

- 循环调用 `run_5m_loss_test.ps1`（用独立进程，因为子脚本失败路径里有 `exit`），每轮默认 600 s，轮间休息 30 s
- 跑完按三个 `*_summary.txt` 解析丢包率与有效性，只把「有效」轮取中位，判 `≤0.5%` 是否达标
- 结果落 `_t\m14_3r_<时间>_summary.txt`，对照行固定引用 12-11 的 0.29 / 1.00 / 6.33（中位 1.00）
- 开跑前打印三条前置：横幅确认 `legacy_only`、5V 适配器供电、压杆固定防待机
- 提醒：结论落地后把 `WIFI_LEGACY_ONLY` 改回 0 重编；若要保留 11b/g 作最终配置，报告须写明理由与 54 Mbps 上限

**同夜：上位机 v0.5 + 收包脚本 v0.5 + 软指标采集包（M3/M4/M5/M18/M19/M20）**

| 文件 | 版本 | 改了什么 | 用途 |
| --- | --- | --- | --- |
| `host/DWGC_Host/main.cpp` | v0.4 → **v0.5** | `TracePlot` 加 `paintCount` 在 `paintEvent` 自增；新增 1 s `paintTimer` 算 `paintRate`，状态栏原“刷新率”改“到达率”并加“重绘 xx Hz”，stdout 每秒打 `paint x.x Hz` | M20 需要的是**真实重绘次数**，不是收包率；两者差多少正好暴露 Qt 事件合并 |
| `tools/udp_recv.py` | v0.4 → **v0.5** | 新增 `HB_HEADER`/`HB_UNPACK` 心跳分支，写 `<stem>_hb.csv`；退出打印 M18（心跳间隔均值/最小/最大）与 M19（B/s 折 kB/s）判定 | 心跳原来只是被 ack 掉，不落盘就没法算周期与带宽 |
| `tools/m_soft_batch.ps1` + `.bat` | 新增 | `-Stage serial` 采 M3/M4（`q` 开 CSV → 静置 20 s → 推满 20 s → 关 CSV）；`-Stage udp` 采 M5/M18/M19（`udp_recv` 30 s）+ M20（`DWGC_Host` 20 s 读 `paint`）；结果写 `_t/m_soft_*.txt` | 六项指标一个入口，免手工敲命令 |

**验证**：上位机 `cmake --build` 通过，CSV 回放自检打印 `paint 49.7 Hz`（50 Hz 源，符合预期）；`udp_recv.py` 本地回环 30 数据帧 + 12 心跳，间隔约 100.5/100.7 ms、两文件行数 31/13；`m_soft_batch.ps1` 语法 0 错、统计函数用合成数据验过（3081 mV → 3823 码 → 11.9 bit）、无串口时能干净退出。**六项指标均未实跑，待上板。**

---

### 2026-12-12　固件 v0.9.17—v0.9.23：帧率相位、按键打点、OLED 任务化、待机判据、深睡上拉

**平台**：Arduino / ESP32-S3（`firmware/DWGC_Joystick`：`DWGC_Joystick.ino`、`config.h`）；PC 侧新增 `tools/key_test.ps1` + `.bat`、`tools/t3_idle_logger.ps1`

**版本一览（一天七版，按时间序）**

| 版本 | 改了什么 | 为什么 |
| --- | --- | --- |
| v0.9.17 | 发送相位由 `tLastSend = now` 改为 `tLastSend += sendPeriod`（落后超 4 周期才重锚）；`# hz` 行新增 `tx=`（每秒实发数据帧数） | 旧写法把主循环每轮 0.5—1 ms 的固定迟到全额累加进周期且永不补偿，实测只有 94.56 fps；改后 45 个窗口 `tx` 恒为 100 |
| v0.9.18 | 采样回调发现 `buttons` 跳变即记 `micros()`，该帧 `endPacket()` 返回后结算，得“按键被采样到 → 报文出队”耗时；新增 `key_n/key_avg_us/key_max_us/key_last_us` 并入 hz 行 | M11 按键响应原来只能靠外部掐表，没有设备侧证据；首测 64 次 max 26.1 ms |
| v0.9.19 | `oledDraw()` 搬出主循环，改 `xTaskCreatePinnedToCore(oledTask, "oled", 4096, nullptr, 1, nullptr, 0)` 跑 core 0；`oledDraw()` 加 `if (g_wr == 0) return;` 防空缓冲；新增 `k` 命令逐次打印 `# key=x.xx ms btn=.. seq=..`（默认关） | OLED 每 500 ms 全屏刷新 1 KB I2C（400 kHz ≈ 25 ms）卡住主循环，正是 max 26.1 ms 的来源；复测 70 次 max 降到 10.11 ms |
| v0.9.20 | `ACTIVITY_MIN` 16→60；漂移告警时附带“待机可能失效，按 z 重取中位”提示 | 零点漂 25 个码值（≈1.25% 满量程）后，静止残差 −25…+30 越过 16，采样回调每 5 ms 刷新无操作计时，待机永不触发 |
| v0.9.21 | 新增 `ACTIVITY_MIN_TRIG`（先 200） | 扳机通路没有 75 mV 死区遮挡，单独慢漂（raw 两分钟 1656→1831→1886 mV，映射 82—137）就足以打死待机，摇杆门槛管不到它 |
| v0.9.22 | 动作判据改为**连续 3 拍（15 ms）都超阈值**才作数；唤醒打印 `# idle: resumed (x=%d y=%d trig=%d btn=%u)`；`ACTIVITY_MIN_TRIG` 定 300 | 单点尖峰会把 15 min 计时清零（实测 18:05、18:12 两次 `resumed` 打断）；同时要能在日志里看出是被哪一路唤醒的 |
| v0.9.23 | 抽出统一入口 `doDeepSleep()`（自动关机与新增串口命令 `o` 共用）；睡前 `rtc_gpio_pullup_en()` / `rtc_gpio_pulldown_dis()` 把 A(18)/B(21) 上拉切进 RTC 域；`#include "driver/rtc_io.h"` | S3 深睡关闭数字域内部上拉，三只按键是纯 `INPUT_PULLUP`、无外部电阻，睡眠瞬间悬空变低 → EXT1 `ANY_LOW` 立刻判成按下，实测“睡 1 秒就醒” |

**改前 / 改后（关键三段）**

① 发送相位（v0.9.17）：

```cpp
// 改前：每发一帧把相位重置到当前时刻，主循环迟到全额累积
tLastSend = now;
// 改后：相位累加，落后超过 4 个周期才重锚
tLastSend += sendPeriod;
if (now - tLastSend > 4 * sendPeriod) tLastSend = now;
```

② 活动判据（v0.9.20—v0.9.22）：原来是“单拍超 `ACTIVITY_MIN` 即刷新无操作计时”，改为“连续 3 拍都超阈值才作数”，并给扳机单独一个 `ACTIVITY_MIN_TRIG 300` 的门槛。

③ 深睡前上拉（v0.9.23）：

```cpp
static void doDeepSleep() {
  rtc_gpio_pullup_en((gpio_num_t)PIN_BTN_A);
  rtc_gpio_pullup_en((gpio_num_t)PIN_BTN_B);
  rtc_gpio_pulldown_dis((gpio_num_t)PIN_BTN_A);
  rtc_gpio_pulldown_dis((gpio_num_t)PIN_BTN_B);
  esp_deep_sleep_start();
}
```

**验证**

- M2：`_t/serial_m2_fps_20261212_1702.log`，45 个连续 1 s 窗口 `tx` 全为 100（min=max=100）。编译 1,023,195 B / 78%、RAM 90,960 B / 27%
- M11：v0.9.18 首测 64 次 max 26.1 ms（`_t/serial_m11_key_20261212_1703.log`）→ v0.9.19 复测 70 次 平均 6.94 / P50 4.89 / P95 9.64 / **max 10.11 ms**，>20 ms 零次（`_t/serial_m11_key_20261212_1719.log`）
- T3：18:48:21 `# idle: auto power off (deep sleep)`（距最后动作 900 s，`_t/serial_t3_final_20261212.log`）；`o` 后端口 18:58:28 消失、18:59:51 才回来，83 s 无枚举（`_t/serial_t3_sleep_20261212.log`）；按 A 唤醒后 `v` 标定仍为 1652/1653/1678/1636/1666
- 编译体积：v0.9.18 1,023,531 / v0.9.19 1,023,751 / v0.9.20 1,023,891 / v0.9.21 1,023,891 / v0.9.22 1,024,083 / **v0.9.23 1,024,339 B（78%）**

**工具与文档同步**

- 新增 `tools/key_test.ps1`（UTF-8 单 BOM）+ `key_test.bat`：自动找非 CH343 串口、发 `s`/`q`/`k`、自检 `tx=100` 不达标直接红字拒测、采 80 s 算平均/P50/P95/max 并判达标
- 新增 `tools/t3_idle_logger.ps1`：参数 `-Port/-TotalSec/-Out/-Cmds`，只发指定字符（不再硬编码 `s`，因为 `s` 是切换命令会把待机关掉），端口断开自动标 `port lost` 并每 1.5 s 重试打开以捕获唤醒横幅
- `docs/测试手册.md`：新增 T0（M2）、重写 T6（M11）、重写 T3（休眠唤醒 + 两个缺陷），§2 数据表补 12-12 八行，§1.2 中“CSV 导致 94.56 fps”更正为相位重置
- `docs/项目状态.md`：补 M12/M13 定稿、M2、M11、T3 四条长记录

**遗留 / 代价**

- 深睡电流**未实测**（无 µA 表）。RTC 上拉约 45 kΩ、两路合计多约 150 µA，报告不能照抄“≈10 µA”，须写“未实测；理论约 0.15 mA 量级”
- C 键 GPIO47 不在 S3 的 RTC GPIO 域（仅 0—21），只能 A/B 唤醒
- 扳机慢漂是硬件现象（raw 两分钟漂 200 mV 以上），残差涨过 300 待机会再次失效，届时按 `z` 重取中位；`ACTIVITY_MIN_TRIG 300` 相对残差 82—137 只有约 2 倍余量
- 12-12 实测中两次工具层教训：pyserial 未安装（改 PowerShell .NET `SerialPort`）；两个记录进程抢同一 COM 口导致 `Access denied`，此后固定先按命令行过滤杀掉旧 logger 再起新进程

---



**平台**：Arduino / ESP32-S3（`firmware/DWGC_Joystick`：`DWGC_Joystick.ino`、`joystick_core.c/.h`、`config.h`）；PC 侧 `tools/udp_recv.py`（v0.4）、`tools/link_test.ps1`

**版本一览（十天十版，按时间序）**

| 版本 | 改动 | 起因 |
| --- | --- | --- |
| v0.9.6 | `WiFi.persistent(false)`；串口 `p` 急救（清 `nvs.net80211`+`phy` 后重启）；标定改**双槽 `cfgA/cfgB` + CRC16 + 序号**；轨压 <3.0 V 拒写 | NVS 半写导致 `softAP()` 成功但射频不发信标 |
| v0.9.7 | AP 信道 1→11，加 `WIFI_MAX_CONN 2` | 现场 ch1 有 8 个 AP，想避开拥挤 |
| v0.9.8 | `WiFi.setSleep(false)`（启动与 `w` 两处）；无客户端时 10 Hz 自适应发包；`endPacket()` stall 计时并入 hz 行 | 断连场景关 modem-sleep；避免 TX 队列堵塞主循环 |
| v0.9.9 | `oledDraw()` 改读环形缓冲最新原始帧 | **OLED 五轴恒 0** |
| v0.9.10 | 新增 `JS_AXIS_INV_MASK`（双杆 X 取反）；`TRIGGER_INVERT` 0→1 | 实测方向与 HID 约定相反 |
| v0.9.11 | `js_trigger_out()` 跨度按电压物理方向选侧；新增串口 `t` | **invert 后行程取错侧** |
| v0.9.12 | `TRIGGER_INVERT` 回落 0；横幅加 `tinv=`/`axinv=` | 上机用 `t` 试出正确极性 |
| v0.9.13 | `g_idleEn` 0→1；横幅加 `idle=` | 排查结束，恢复必达项 |
| v0.9.14 | 活动判据加 `ACTIVITY_MIN=16`；新增 `z`（只重取中位） | **扳机静止残差 −8 让待机永不触发** |
| v0.9.15 | `calSane()` 三重校验；新增 `v`（回读六路原始 mV） | 悬空时误把 3135 mV 当中位写进 NVS |

**改前 / 改后（四处关键代码）**

① OLED 取值（v0.9.9）：
```cpp
// 改前：pkt 是断链回中后的对外报文，裸板无客户端时全 0
g_oled.printf("X %5d  Y %5d\n", pkt.x, pkt.y);
// 改后
uint32_t wrNow = g_wr;
SampleRec s = g_ring[(wrNow - 1) & (RING_CAP - 1)];
g_oled.printf("X %5d  Y %5d\n", s.x, s.y);
```

② 扳机跨度选侧（v0.9.11）：
```cpp
// 改前：跨度跟着"翻转后的符号"走
float d = cfg->trig_invert ? (c->trig_center_mv - mv) : (mv - c->trig_center_mv);
int neg = (d < 0.0f);
float span = neg ? c->trig_span_neg_mv : c->trig_span_pos_mv;
// 改后：跨度跟着电压的物理方向走，翻转只影响最终符号
float raw  = mv - c->trig_center_mv;
float span = (raw < 0.0f) ? c->trig_span_neg_mv : c->trig_span_pos_mv;
float d    = cfg->trig_invert ? -raw : raw;
```

③ 活动判据（v0.9.14）：
```cpp
// 改前：轴值非 0 就算"有人在用"
if (ax.buttons != 0 || ax.x != 0 || ... || ax.trig != 0) g_lastActivityMs = millis();
// 改后
if (ax.buttons != 0 ||
    abs((int)ax.x) >= ACTIVITY_MIN || abs((int)ax.y)  >= ACTIVITY_MIN ||
    abs((int)ax.x2) >= ACTIVITY_MIN || abs((int)ax.y2) >= ACTIVITY_MIN ||
    abs((int)ax.trig) >= ACTIVITY_MIN) g_lastActivityMs = millis();
```

④ 标定防呆（v0.9.15）：
```cpp
#define CAL_SANE_LO 200.0f
#define CAL_SANE_HI 2950.0f
static bool calSane(const void *raw) { ... }   // 形参必须 void*：.ino 顶部自动生成原型，签名里出现 ParamBlob 会报"未声明"
```

**原因**：
1. **OLED 恒 0**：显示画的是 `pkt.x/pkt.y/pkt.trig`。`pkt` 是要发出去的报文，断链（`g_linkLost=1`）时五个轴被强制回中成 0；裸板调试没有客户端连着，屏幕就永远是 0。12-08 已把串口 CSV 改成打 `s.x`，OLED 这一处漏了，同一个坑。
2. **扳机跨度**：两侧行程天生不对称（中位 1666 → 下 20 用掉 1646 mV、上 3135 只有 1469 mV）。翻转符号后按 `d` 的正负去选 span，等于拿 1469 当"往下推"的满行程，推到底 `t` 冲到 1.12 被截断 → 提前饱和、后段没分辨率，反方向又永远到不了 ±1000。
3. **待机不触发**：判据是"轴值非 0 即算操作"，而扳机静止残差实测 −8（中位漂移约 37 mV，越过 25 mV 死区），采样回调每 5 ms 刷一次计时，30 s 永远到不了。**把 `g_idleEn` 改回 1 并不能解决，问题在判据不在开关**——这一点先按"总开关"排查过一轮，走错了方向。
4. **NVS 加固**：12-09 的 AP 不可见定位为 NVS WiFi/AP 配置半写损坏，时间线与 0.8 s 复位循环中写 NVS 被打断吻合；故热点配置不再每次写盘（`persistent(false)`），标定改双槽 + CRC + 序号，并加轨压门槛。

**影响**：协议、引脚、报文、轴量程均不变；`ParamBlob` 结构与 `PARAM_VERSION` 未动，**旧标定继续可用**。新增串口命令 `t`（扳机方向，不落盘）、`z`（只重取中位，不动量程）、`v`（原始 mV 回读）。默认值变化：`TRIGGER_INVERT=0`、`JS_AXIS_INV_MASK=0x05`、`g_idleEn=1`、`ACTIVITY_MIN=16`、`WIFI_CHANNEL=1`（从 11 退回）。编译 **1,027,867 B / 78%、RAM 90,872 B / 27%**。

**验证**：
- **1 m 复跑**：`_t/udp_1m.csv` 6,517 帧 / 69.79 s / 93.4 fps，丢 82 包 = **1.24%**（同毫秒跳变 40、真断流 42），最长断流 14 包 / 59.6 ms，`stall=0`、`drop=0`；设备侧 `seq` 实发 6,599 帧（94.56 fps）；`_t/wlan_1m.log` 全程 ch1 / RSSI −41 dBm，无一秒离开 AP。同链路历史：59.28% → 35.40% → 16.31% → **1.24%**。
- **标定**：五通道满量程 LX 54..3135、LY 45..3135、RX 10..3135、RY 8..3125、TRIG 20..3135 mV；中位 L 1648/1648、R 1670/1638、T 1666；落盘 `cfgB seq=4 crc=E817`，原始数据 `_t/cal_1210_capture.csv`（4,814 帧）。
- **待机**：复位后静置，36 条 `# hz` 正好 30 秒后出现 `# idle: standby (display off, telemetry paused)`，CSV 停在 `t≈30.5 s`；`# idle: resumed` 已复现。
- **防呆**：悬空状态下输出 `# nvs: slot cfgA failed sanity check, ignored`、`# nvs: one slot invalid (A=0 B=1), used cfgB`、`# zero: refused, raw ... look disconnected`，三处均实测命中；恢复接线后 `z` 重取中位 L 1575/1580、R 1600/1560、T 1596（`cfgA seq=5`）。
- **遗留**：设备只发 94.56 fps（推断 CSV 半速打印挤占主循环，可用 `q` 关 CSV 复核）——**12-12 已推翻**：关掉 CSV 仍只有 94—95 fps，真因是发送相位重置，v0.9.17 改相位累加后 `tx` 稳定 100；15 min 深度休眠与按键唤醒未实测——**12-12 已实测通过**（v0.9.23）；5 m 缺测距工具。

---

### 2026-12-09　固件 v0.9.4 / v0.9.5：AP 启动结果可见、排查期关闭待机；定位并修复 NVS WiFi/AP 配置损坏（热点搜不到）

**平台**：Arduino / ESP32-S3（`firmware/DWGC_Joystick`、`firmware/WifiDiag`）

**文件与位置**：
1. `firmware/DWGC_Joystick/DWGC_Joystick.ino` → `setup()` 的 WiFi 段（约第 651—675 行）、串口指令区（约第 1012—1019 行）、`g_idleEn` 初值（第 163 行）、版本号四处；
2. `firmware/WifiDiag/WifiDiag.ino` → `setup()` 的事件注册与 AP 重启段（第 140—172 行）、事件回调 `default` 分支（第 108—110 行）。

**改前**：
```cpp
WiFi.mode(WIFI_AP);
WiFi.softAP(WIFI_SSID, WIFI_PASS);       // 返回值丢掉
// ...
static uint8_t g_idleEn = 1;
```
```cpp
// WifiDiag：先 mode() 再注册，AP_START 已经发完
WiFi.mode(WIFI_AP);
WiFi.setTxPower(...);
esp_event_handler_register(WIFI_EVENT, ...);
```

**改后**：
```cpp
WiFi.mode(WIFI_AP);
bool apOk = WiFi.softAP(WIFI_SSID, WIFI_PASS);
// 横幅后补一行：# ap: softap=? ch=? mode=? txp=?
// 串口 w：当场重试 softAP 并回读
static uint8_t g_idleEn = 0;   // 排查期临时关待机，交付前必须改回 1
```
```cpp
// WifiDiag：mode() 之后注册（默认事件循环已建），再 OFF→ON 重启让 AP_START 重发
WiFi.mode(WIFI_AP);
esp_event_handler_register(WIFI_EVENT, ...);
WiFi.mode(WIFI_OFF); delay(500); WiFi.mode(WIFI_AP);
bool ok = WiFi.softAP(...);
```

**原因**：12-09 烧录后手机与电脑都搜不到 `DWGC-AP`。排查确认：`softAP()` 返回 true 只代表配置成功；`AP_START` 确实触发、`ch=1`、`txpower=20 dBm`、AP MAC 合法（`12:BD:A3:63:00:9C`）、`boot#` 恒 1、`heap` 稳定；板子自身扫描 24—26 个 AP、−38…−60 dBm 正常；反向 STA 连接手机热点可关联并 DHCP 成功（`10.77.105.111`），证明 PA、天线与收发链路均正常。结论：**NVS 中 WiFi/AP 配置（或 PHY 校准数据）损坏**，驱动接受配置并触发 AP_START，但信标没有真正发出；时间线与 12-05 每 0.8 s 复位循环中写 NVS 被打断吻合。另修正 WifiDiag 两处诊断假象：事件注册顺序导致漏掉 AP_START；`WiFi.macAddress()` 读的是 STA 网卡，AP-only 下返回全零，AP MAC 应读 `softAPmacAddress()`。

**影响**：协议、引脚、报文、轴量程均不变。`g_idleEn=0` 是排查期临时值，**交付前必须改回 1**，否则任务书 1(6) 与 M28 不成立。WifiDiag 的改动只影响诊断固件，不影响主固件。

**验证**：
- `esptool erase-flash`（10.3 s）+ 重烧 WifiDiag 后，`DWGC-AP` 立即出现在扫描中（93%，2.4 GHz/ch1/802.11n）；
- 重烧主固件 v0.9.5（1019968 B / Hash verified）后复测，`DWGC-AP` 扫描质量 97%、`connectable=True`；
- 反向链路：`STA_CONNECTED` + `GOT_IP 10.77.105.111`，rssi −28…−31，持续 30 s 以上；
- 证据：`_t/wifidiag_before_erase_1209.log`、`_t/sta_join_1209.log`、`_t/ap_after_erase_1209.log`；同日 14:07/14:17 的 `_t/udp_log_1209_ok.csv`、`_t/udp_log.csv` 证明故障前链路正常。
- 注意：全片擦除清空了 NVS，摇杆零点/极值/死区需重做 `c`（左摇杆再 `e`）。

---

### 2026-12-08　固件 v0.9.2 / v0.9.3：串口 CSV 改打原始轴值（脱离断线回中）；HID 变更判据并入按键

**平台**：Arduino / ESP32-S3（`firmware/DWGC_Joystick`）

**文件与位置**：`firmware/DWGC_Joystick/DWGC_Joystick.ino` —— ① `loop()` 的 CSV 打印分支（约第 735—744 行）；② `loop()` 的 HID 分支（约第 703—730 行）；③ 版本号三处（文件头注释、`oledBegin()` 欢迎行、`oledDraw()` 标题、`setup()` 启动横幅）

**改前**：
```cpp
Serial.printf("%lu,%d,%d,%d,%d,%d,%u,%u,%u\r\n",
              (unsigned long)s.t_us, rx, ry, rx2, ry2, rt,   // 对外值，断线即被置 0
              s.buttons, s.vbat, pkt.seq);
...
bool changed = (nx != hx) || (ny != hy) || (nz != hz) || (nrz != hrz) || (nt != htrig);  // 只比五个轴
```

**改后**：
```cpp
Serial.printf("%lu,%d,%d,%d,%d,%d,%u,%u,%u\r\n",
              (unsigned long)s.t_us, s.x, s.y, s.x2, s.y2, s.trig,   // 滤波原始值
              s.buttons, s.vbat, pkt.seq);
...
static uint32_t hBtn = 0;
bool changed = (nx != hx) || (ny != hy) || (nz != hz) || (nrz != hrz) ||
               (nt != htrig) || (btns != hBtn);          // 按键也进判据
if (!hidSent || changed || (millis() - tLastHid) >= HID_HEARTBEAT_MS) {
  Gamepad.send(nx, ny, nz, nrz, nt, 0, HAT_CENTER, btns);
  hx = nx; hy = ny; hz = nz; hrz = nrz; htrig = nt;
  hBtn = btns; tLastHid = millis(); hidSent = true;
}
```

**原因**：两处都是「变量选错了」，不是性能问题。

CSV 那处：`rx..rt` 是**断线回中之后**的对外值，没有客户端连 AP 时 `g_linkLost=1`，五轴被整体置 0。12-08 上午 11:00—11:22 抓的 `_t\serial_lj2.txt`（745 行）与 `_t\serial_rj4.txt`（698 行）五轴恒 0，看起来像「摇杆没接」，实际是打错了变量。要看真实值只能把电脑连上 `DWGC-AP`，而连上就断外网——等于把「标定」和「查资料」互斥，一天里反复切网。断线回中本来是给游戏端用的安全行为，调试口必须看原始值。

HID 那处：按键只靠 100 ms 心跳补发。按住不放能在 100 ms 内传到，但一次短于 100 ms 的快按若整体落在两次心跳之间，上位机一帧都收不到，游戏里就是「点了没反应」。轴值可以容忍一个心跳的延迟，按键不行——它是离散事件，必须即时上报。

**影响**：报文 16 B、端口 4210、轴量程 ±2000/±1000、引脚、CSV 列序（仍是 9 列 `t_us,x,y,x2,y2,trig,btn,vbat,seq`）全部不变。变的是 **CSV 列的语义**（改前=对外值，改后=滤波原始值）和 **HID 的触发条件**。版本号 v0.9.1 → v0.9.2（CSV）→ v0.9.3（按键），分两次上板。`config.h` 未动。

**验证**：两次均已烧录上板。v0.9.2 的证据是 14:30 的 `_t\sweep_full.log`（4321 行，其中 645 行轴值非零）：四轴 −2000…+2000、扳机 −1000…+1000，`cost=907 µs`、`drop=0`、`link=1`、`bat=3.0—3.5 V`；同日 11:00—11:22 旧口径的 0 值文件保留作反例。v0.9.3 的编译占用**未留档**（`firmware/_build_v10` 只有 bootloader，没有 app bin），M11「按键 ≤20 ms」**未测**（CSV 只有 50 行/s，分辨不了 20 ms），只确认三个按键位 bit0/1/2 在扫描期间都出现过。

**同日新增 `tools/udp_test.bat`（平台：Windows 工具）**：`cd /d D:\DWGC` → `python -u tools\udp_recv.py _t\udp_log.csv`，固定监听 `0.0.0.0:4210`、期望来源 `192.168.4.1`，按 Ctrl+C 正常关文件。目的：把「连上 AP 后能否收到 16 B 包」做成双击即用，不用每次敲命令行。**验证**：15:28 实跑一次，`_t\udp_log.csv` 只写出表头 `t_ms,seq,x,y,x2,y2,trig,buttons,vbat,lost`，0 包；当时是否已连 `DWGC-AP`、固件是否处于 UDP 模式、4210 是否被防火墙拦，都没留记录，原因未定位（见 §5 第 20 项）。

### 2026-12-07　固件 v0.9.1：撤掉 Wi-Fi 限功率改回满功率（推翻 12-05 归因）；新增 `WifiDiag` 诊断固件

**平台**：Arduino / ESP32-S3（`firmware/DWGC_Joystick`、`firmware/WifiDiag`）

**文件与位置**：`firmware/DWGC_Joystick/DWGC_Joystick.ino` → `setup()` 里 `udp.begin()` 之前（约第 609—625 行）；版本号 3 处（文件头注释、`oledBegin()` 的欢迎行、`oledDraw()` 标题、启动横幅 `printf`）

**改前**：
```cpp
WiFi.mode(WIFI_AP);
WiFi.setTxPower(WIFI_POWER_11dBm);   // 12-05 加的限功率
WiFi.softAP(WIFI_SSID, WIFI_PASS);
```

**改后**：
```cpp
WiFi.mode(WIFI_AP);
WiFi.softAP(WIFI_SSID, WIFI_PASS);   // 满功率（默认 20 dBm），限功率已撤
```

**原因**：12-05 把「`softAP` 前每 0.8 s 一次 `rst:0x1 (POWERON)`、无 BOD」归因为 Wi-Fi 起振峰值顶进 3V3 稳压器过流，但那只是相关不是因果——当时的变量（电源、线材、固件版本）没有隔离。12-07 写 `firmware/WifiDiag`（`RTC_DATA_ATTR` 启动计数 + `WiFi`/`IP` 事件回调 + `esp_wifi_get_max_tx_power` 回读 + 断连 reason 码表 + 纯 ASCII 日志）做对照：**20 dBm 满功率、电脑 USB 口供电，`up=630s` 起连跑 10 min 30 s，`boot#` 恒为 1、`heap` 267684→264704 B 后稳定、零复位**；客户端 `STA JOIN`（e4:5e:37:33:62:8d）→ `DHCP OK 192.168.4.2` → `rssi=-37 dBm` 全通。既然满功率不复位，11 dBm 就白丢 9 dB 余量（5 m 链路余量 44 dB→35 dB），对 M12—M14 只减不加，故撤除。「连不上」的真实原因在客户端侧：SSID 由 `ESP32-S3_Hotspot` 改为 `DWGC-AP` 后电脑/手机仍用旧配置去连，Windows 只报「无法连接到此网络」；手机对无外网出口的独立 AP 判「无 Internet」并自动切回移动数据。

**影响**：报文、端口 4210、16 B 契约、引脚、CSV 列序、轴量程全部不变；仅射频功率与版本号字符串变化。链路余量回到 20 dBm 档（5 m 自由空间损耗 ≈66 dB，20 dBm 配 −90 dBm 约 44 dB 余量，11 dBm 时约 35 dB）。`config.h` 无改动（没新增宏）。版本号 v0.9 → **v0.9.1**，用于和 12-04 限功率版区分。

**验证**：重编并烧录通过 —— `Sketch uses 1021625 B / 77%`、`RAM 90764 B / 27%`，烧录回执 `Wrote 1021872 bytes / 658259 compressed / 9.4 s / Hash verified`。串口 12 s 原始日志（`_t\serial_capture.txt`，18 352 B）实测：`# DWGC joystick v0.9.1 | Fs=200 Hz Fp=100 Hz`、`hz=200 dt_us avg=5000 cost=892 drop=0`、`link=1`。**未验证项**：板子当前未接任何模块，四路模拟全悬空，`# center L=369/350 R=334/78 T=532 mV` 无意义；`# oled: ok (128x64 @0x3C)` 是 I2C 悬空时的假阳性，不能当 OLED 已接好的证据。**此时按 `c` 会把噪声当中位写进 NVS 且断电不丢**，接线后必须先 `r` 再 `c`。

**同日新增 `firmware/WifiDiag/WifiDiag.ino`（平台：Arduino / ESP32-S3）**：

| 改动 | 说明 | 为什么需要它 |
| --- | --- | --- |
| `RTC_DATA_ATTR static uint32_t g_bootCount` | RTC 内存不随普通复位清零，每秒打印 `boot#` | 判断「是否在复位循环」不再靠人眼数日志，`boot#` 每秒 +1 就是复位 |
| `esp_event_handler` 监听 `WIFI_EVENT` / `IP_EVENT` | 打印 `STA JOIN` / `STA DROP reason=` / `DHCP OK ip=` | 把「能搜到连不上」拆成握手超时（15/204）、认证失败（2/202）、拿不到 IP 三段 |
| `esp_wifi_get_max_tx_power()` 回读 | 开机打印实际功率 dBm | 光看代码写了 `setTxPower` 不算数，驱动未起时该调用无效 |
| `#define TX_POWER_DBM 20` | 20 = 满功率（约 350 mA 峰值）、44 = 11 dBm | 同一份固件两档对照，一次重烧就能复现/排除「限功率才稳」 |
| 日志全 ASCII | 串口助手按 GBK 解 UTF-8 会全乱码，乱码会误导判断 | 12-05 那次「串口全是乱码」就是这个原因，不是板子坏 |

`firmware/WifiCheck` 自本日起**停用**（只开 AP 打 station 数，判不出复位与关联阶段），文件保留作历史。**验证**：`WifiDiag` 实测日志与上述 10 min 30 s 结论一致；`WifiCheck` 未再烧录。

---

### 2026-12-06　文档口径：第四层由「本地档案」回调为「OneNET 旁路托管」（代码未落地）

**平台**：报告与契约（`firmware/`、`host/`、`tools/` 均未改动）
**文件**：`李阳-2025520957-...可行性报告_修订版.docx`（14 处）、`项目配置指令.md` §0、本文 §4/§5
**触发**：用户确认持有 OneNET 账号，要求云端承担配置档案与升级包的保存。原报告写的是降级方案「改为终端自建本地 JSON 档案」，现按目标方案改写，并保留本地双副本作兜底。

| # | 位置 | 改前 | 改后 |
| --- | --- | --- | --- |
| 1 | 报告 2.1 首段 | 第四层「由本地 JSON 替代云平台」 | 由 OneNET 承担：MQTT 上报四套档案到物模型、换机按设备名拉取、升级包经平台通道下发；**实时通路仍走 UDP**，云端不参与实时控制；断网回落本地 JSON 与 NVS |
| 2 | 报告 2.1(4) / 2.2.6 | 档案只存终端与上位机两处 | NVS + 上位机 JSON + OneNET 三处，两副本互为兜底、按版本号增量同步 |
| 3 | 报告 2.3.1 / 2.3.3 | 无云端 | 选型与客户端实现：三元组从 NVS 读、**只在变更时上传全文**（控免费额度）、换机拉取后按本地规则校验、升级包走 HTTP 整包 + CRC32 校验 + 双分区回退 |
| 4 | 报告 3.1 / 3.2 | 只写局域网条件 | 补外网通路：AP+STA 双模、AP 与 STA 强制同信道、热点固定 1/6/11；预案「配额或网络不达标则退回纯本地」；末段改为「双路兜底」并给指标 ≤10 s / ≤5 s / ≤30 s |
| 5 | 报告 表1.1 / 表2.3 / 表3.1 / 图2.1 | 无云端项 | 依次补「OneNET 档案备份」、3(7) 行三处同步与 ≤10 s 指标、软件行与仪器行拆分热点用途、顶层框改「OneNET 云端 / 本地档案层」 |

**为什么切在旁路**：任务书只要求「同步采集 + 无线传输 + 上位机与移动端显示」，云端不是必需项；但用户已有账号且要求做，而档案与升级包是低频、可容忍秒级延时的业务，放云端不会破坏 100 帧/s 的实时链路。本地 JSON 与 NVS 双副本保留，答辩现场不联网也能演示换机恢复，不把成败押在校园网或手机热点上。

**刻意不做的取舍**：
- **实时数据不上云**。100 帧/s × 16 B 若走 MQTT，1 小时约 5.7 MB、几十万条消息，免费额度必然打爆，且延迟从 <15 ms 抬到秒级，M12—M14 直接不达标。
- **设备密钥不进源码与报告**。三元组存 NVS，报告只写「从 NVS 读取产品标识与设备密钥」，避免仓库公开后他人冒用设备身份。
- **不引入云服务器 / 域名 / 证书**。免费版够 1 台设备与少量消息；平台若不给 OTA 通道，升级包改由 GitHub/Gitee Release 托管 `.bin`，终端侧逻辑不变。

**影响**：固件体积、RAM、报文格式、UDP 契约全部不变。
**验证**：报告经 18 页 PDF 逐页目视核验（图 2.1 新文案、表 2.3 新指标、3.2 新增三段均无溢出），7 表 2 图齐、引用首现顺序仍 1→15、正文中文字 3399 + 4758 + 1454。**代码零改动**，固件仍 v0.9 无 MQTT —— 见 §5 第 14 项。

---

### 2026-12-05　固件限 Wi-Fi 发射功率 11 dBm：修复上电复位循环；新增原理图与串口排查工具

**平台**：Arduino / ESP32-S3（`firmware/DWGC_Joystick`），另含 PC 工具链（`tools/`、`firmware/WifiCheck/`）

**文件与位置**：`firmware/DWGC_Joystick/DWGC_Joystick.ino` → `setup()` 里 `esp_timer_start_periodic()` 之后、`WiFi.softAP()` 之前（约第 610 行）

**改前**：
```cpp
WiFi.softAP(WIFI_SSID, WIFI_PASS);
udp.begin(UDP_PORT);
```

**改后**：
```cpp
WiFi.mode(WIFI_AP);                       // 先把 Wi-Fi 驱动拉起来
WiFi.setTxPower(WIFI_POWER_11dBm);        // 驱动没起来时这句无效
WiFi.softAP(WIFI_SSID, WIFI_PASS);
udp.begin(UDP_PORT);
```

**原因**：板子在 `softAP` 之前反复重启——串口每 0.8 s 输出一次 `rst:0x1 (POWERON)`，且全程没有 BOD 记录。裸板配充电宝 2 A 输出、三种电源、两个 USB 口表现完全一致，说明不是供电不足，而是电压被彻底切断：Wi-Fi 起振峰值电流把板载 3V3 稳压器顶进过流保护（打嗝），固件永远走不到 `softAP` 之后一行。默认 20 dBm 峰值约 350 mA，降到 11 dBm 约 200 mA。

**影响**：报文格式、端口、引脚、CSV 列序、HID 描述符全部不变，只改射频功率。链路预算按 5 m 核算：2.4 GHz 自由空间损耗 20log₁₀(2400 MHz) + 20log₁₀(5 m) − 147.55 ≈ 66 dB，11 dBm 发射配 −90 dBm 接收灵敏度仍有约 35 dB 余量，多径与人体遮挡各扣 10 dB 仍够，M12—M14 不受损。Flash / RAM 变化未测量（仅两条调用）。

**验证**：改动已随 `d52f35a` 提交，但**未重新编译、未复测**：11 dBm 下是否还出现 `rst:0x1 (POWERON)`、能否稳定跑过 `softAP` 与 100 帧/s 上报，均待上电验证；Flash/RAM 占用待补测。**未复测前不得写「已解决」**。

**同日新增排查工具（平台：PC）**：

| 文件 | 作用 | 为什么需要它 |
| --- | --- | --- |
| `tools/alive_watch.py` | 只被动读串口，显式保持 DTR/RTS 释放，判断板子里在跑的固件是否还活着 | 与 `read_banner.py` 相反——后者拉 RTS 复位抓横幅。排查复位循环时任何一次误拉 RTS 都会把现场清掉 |
| `firmware/WifiCheck/WifiCheck.ino` | 最小固件：只 `mode(AP)` + `softAP(..., ch=1, hidden=0, max=4)`，每 5 s 打印 station 数 | 把「复位」从业务固件里剥离，判断是 Wi-Fi 本身还是主固件别的部分引起 |
| `tools/extract_sch.py` | 用 pypdf 抽 GEC-M4 原理图 PDF 文字层 → `_prestudy/sch_text.txt` | pdfplumber 未装；原理图是矢量 PDF，网络标签与位号都在文字层 |
| `tools/render_sch.py` | 用 PyMuPDF 把指定页渲染成 PNG（可裁剪放大） | 纯文本丢了连线关系，需要看图确认哪根线接哪个脚 |
| `tools/sch_spans.py` | 按 y 坐标归组导出文字，还原「网络标签 ↔ 引脚号 ↔ 复用名」 | 同一行三段文字靠肉眼对图易错，按坐标配对可靠 |
| `tools/annotate_board.py` | 在 F407 实物图上标注摇杆/按键接线位置（v5 定稿） | 预研板的三个 UART 跳线座是 2×3 二选一结构，丝印需实读后才能定标注 |

**验证**：五个脚本 12-05 均实际跑过并产出（`_prestudy/sch_text.txt`、`sch_spans_p1/p3/p6.txt`）；WifiCheck 是否烧录、`alive_watch.py` 抓到什么，**未留存日志，待补**。

---

### 2026-12-04　v0.9：《课题任务书》1(1)—1(7) 七项功能补齐

**平台**：Arduino / ESP32-S3
**文件**：`DWGC_Joystick.ino` / `config.h` / `pins.h` / `joystick_core.c` / `joystick_core.h`
**触发**：以《课题任务书》第三部分为准逐项核对代码。结论是任务书七项里有五项只实现了一半或根本没实现，方案书里那些"看起来已完成"的条目多数只是文档写了、代码没有。

| # | 任务书条目 | 改前 | 改后 |
| --- | --- | --- | --- |
| 1 | 1(3)「两种输出方式，**可切换使用**」 | HID 与 UDP 永远同时输出，"同时"不等于"可切换"，且接游戏时 CSV 与 Wi-Fi 白占 5 ms 周期 | 新增 `g_outMode` 三档 `OUT_BOTH/OUT_HID/OUT_UDP`，串口 `m` 键循环；HID 档不跑 UDP/CSV，UDP 档不发 HID。模式写入 NVS，下次上电沿用 |
| 2 | 1(4)「**心跳维持**」 | 只有 HID 层的心跳（`HID_HEARTBEAT_MS`），UDP 侧没有任何心跳，上位机无法区分"设备卡死"与"没在动" | 新增 16 B `Heartbeat`（magic `0xA6`、seq、uptime、rail_mv、bat_low、mode、clients、drift），100 ms 一发，与数据帧同端口靠 magic 分流 |
| 3 | 1(4)「**断线判定、轴值回中**」 | 完全没做。上位机重连后会先执行"最后位置"，表现为手已松开、角色仍在往一个方向走 | 判据两级：①**主判据**上位机每收到一个心跳就回 2 B ack（`0xA7`），固件 100 ms 判一次、300 ms 收不到即置 `g_linkLost`（对应 M15 ≤300 ms）；②兜底：从未收到过 ack 的老客户端退回「无客户端 + `LINK_LOST_MS`(3 s)」。断线期间数据帧 `rx/ry/rx2/ry2/rt` 全部强制 0，ack/客户端一回来立刻恢复，不设重连冷却 |
| 4 | 1(5)「采集**零点与极值**」 | 只有零点（`c` 键标中位），端点一律用标称 0 / 3100 mV。10 kΩ 电位器两端实际到不了理想值 → 推到边只剩 85% 左右 | 采样回调新增 `trackExtremes()`，用**滤波后** mV 持续累计四轴与扳机的实际端点（用原始值会被毛刺抬高，端点附近曲线变软）；`c` 键调用 `applyExtremes()` 一并写入，跨度 <200 mV 的轴退回标称；`r` 键清空重学。`js_pair_out()` 增加 `pair` 参数，按轴取实测边界 |
| 5 | 1(5) 延伸（方案书 M24）「中位漂移」 | `g_driftAlarm` 变量声明了但从未被赋值，等于没有 | 只统计**静止样本**（瞬时值在 2 倍死区内），5 s 慢平滑后偏移超 `DRIFT_THRESH_MV`(60 mV) 且持续 `DRIFT_WIN_MS`(60 s) 才置位，随心跳 `hb.drift` 上报 + 串口告警 + 紫灯 |
| 6 | 1(6)「**显示电量、低电量提醒**」 | 只有串口 `bat=x.xxV`，没有任何本地显示 | 新增 OLED 状态页（SSD1306 128×64，I2C GPIO8/9，400 kHz，500 ms 全屏刷新）：供电电压 + 链路客户端数 + 四轴与扳机实时值 + 死区 + 漂移 + 待机时长。另加板载 WS2812 四色灯（绿正常/黄断链/红低电/紫漂移），无屏也有本地提示。**口径说明**：分压现接 3V3 轨（LDO 恒定），只能判供电中断、算不出电池容量，所以默认显示 `PWR x.xxV EXT OK`；改接电池正极后把 `VBAT_SRC` 置 1 才显示 `BAT nn%` |
| 7 | 1(6)「**无操作休眠与自动关机**」 | 没有 | 两段：`IDLE_SLEEP_MS`(**30 s**，对齐 M28 原文) 进待机（关屏 + 停 UDP/CSV，仍保持 HID 与 AP）；`IDLE_POWEROFF_MS`(15 min) 走 `esp_deep_sleep_start()`。「无操作」只认摇杆/按键动作，**不看链路是否连着**——早先按链路刷新无操作计时会让 M28 永远测不出来；装机和长跑数据时用串口 `s` 临时关掉整套待机逻辑（不落盘）。唤醒源两路：EXT1 引脚 18/21 任意拉低 + RTC 定时器 10 min 兜底。**注意**：C 键 GPIO47 不在 S3 的 RTC GPIO 域（仅 0—21），深睡做不了唤醒源。**12-12 更正两处**：①原写「约 10 µA」是芯片手册值、从未实测，v0.9.23 又把 A/B 上拉切进 RTC 域（约 150 µA），口径改为「未实测，理论约 0.15 mA 量级」；②「模块若无外部 10 kΩ 上拉则 EXT1 不成立」已被 RTC 域上拉替代，实测按 A 可唤醒 |
| 8 | 1(7)「参数**断电保存、上电自动加载**」 | 所有校准值都是编译期常量，改一次要重编译重烧 | 新增 `Preferences`（NVS，命名空间 `dwgc`）存取 24 项：四轴中位、扳机中位与两侧跨度、四轴实测极值（8 项）、死区、扳机死区、折线拐点与增益、输出模式、版本号。`setup()` 先 `loadParams()` 再决定要不要现场标定 —— 顺序反了会每次开机用当前姿态覆盖已存中位，摇杆不在中位时校准值当场作废 |

**刻意不做的取舍**：
- **深度休眠默认开启**，但加 10 min 定时器兜底。纯靠按键唤醒的"真关机"在没做外部上拉的模块上会把设备锁死，答辩现场无法恢复，风险大于收益。
- **不加"电量百分比"的假数据**。3V3 分压下 LDO 输出恒定，硬算百分比只会显示一个永远不变的数，属于自欺。改为显示供电电压 + `EXT/LOW` 状态，并在 `config.h` 留 `VBAT_SRC` 开关给换过电阻后的场景。
- **OLED 全屏重绘**而非局部刷新。1 KB @400 kHz 约 25 ms、500 ms 一次，占空 5%；局部刷新要维护脏区，收益不值得这个复杂度。采样在 `esp_timer` 任务里跑，不受这 25 ms 阻塞影响。

**影响**：Flash **1018479 B / 77%**（v0.8 为 962823 B，+55596 B，主要是 Adafruit SSD1306 + GFX + Wire），RAM **90888 B / 27%**（+1824 B，主要是 OLED 1 KB 帧缓冲）。
**依赖新增**：`arduino-cli lib install "Adafruit SSD1306"`（连带 `Adafruit GFX Library`、`Adafruit BusIO`）。不装库会编译失败；不想用屏时把 `OLED_ENABLE` 置 0 可整块裁掉。

**验证**：`arduino-cli compile --fqbn esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=cdc,FlashSize=8M,PSRAM=enabled` 通过。**未上板**，OLED 是否报 `# oled: ok`、极值标定是否收敛、休眠唤醒是否正常，都必须接线上板后验。

---

### 2026-12-04　v0.8：原理性修正 10 项（对齐任务书与方案书口径）

**平台**：Arduino / ESP32-S3
**文件**：`joystick_core.c` / `joystick_core.h` / `config.h` / `pins.h` / `DWGC_Joystick.ino`
**触发**：按任务书 3(2)(3)(6) 与方案书 M6/M10/M11/M27 逐条比对代码，找"从原理上就不成立"的地方。

| # | 改前（原理上不成立的点） | 改后 | 依据 |
| --- | --- | --- | --- |
| 1 | `js_map()` 各轴独立判死区 = **方形**死区，斜向小幅推时两轴都越限，输出一个假的斜向小值，方向还会在四角跳变 | 新增 `js_pair_out()`：两轴**联合**判定，按合成位移 `√(dx²+dy²)` 与半径比较，圆内整体归零，方向角不变 | 任务书 3(2)「设置圆形死区」 |
| 2 | 映射是**单段线性** | 新增 `curve_apply()`：两段折线，锚在 (0,0) 与 (1,1)，拐点 `knee=0.30`、`gain=0.15`，内圈斜率 0.50（细调）/外圈 1.21（快调） | 任务书 3(3)「经分段线性映射」 |
| 3 | 归一化基准用理论 `3300 mV`，但 11 dB 衰减**实测 3097 mV 就饱和** → 正向永远只到 87.7%，且正负不对称 | 新增 `ADC_SAT_MV=3100`，`g_cfg.adc_max_mv` 改用该值 | 实测满码 3097 |
| 4 | 环形死区在**归一化空间**判，而量程 0—3100 / 中位 1650 导致正向只剩 1450 mV、负向有 1650 mV。同一 dz 阈值反向折算成 85 mV，死区被拉成水滴形，与任务书 3(2)「圆形」不符 | 改在 **mV 空间**判 `dx²+dy² ≤ dz²`，得到物理意义上的圆；同时沿方向算出 `r_max`（两轴谁先到边），`t=(r−dz)/(r_max−dz)` 保证两端精确满偏 | 量程不对称是物理事实，不能在归一化空间掩盖 |
| 5 | `js_trigger_out()` 与 `js_axis_out()` 只从**分子**扣死区、分母不扣 → 满偏只能到 98.3% / 91.7% | 分母同步扣死区 | 满量程必须可达 |
| 6 | OLED 用 GPIO16/17，而 **GPIO16 是板载 WS2812 灯的数据脚**（丝印 `RGB`/`IO16`，上拉只到 1340 mV）；且"I2C 占用 ADC 通道"的理由本身不成立——I2C 是数字功能 | 回到 GPIO8/9 | 引脚实测 + 功能分类 |
| 7 | `VBAT_LOW_MV=4600` 按 5 V 轨写，接 3V3 后**恒报警**；且该宏**定义了从未被消费**，等于有阈值没告警 | 改 2900，并在采样回调加判定 + 100 mV 回差，每秒打印 `bat=x.xxV low=N` | 任务书 3(6)「低电量提醒」 |
| 8 | 按键裸 `digitalRead()`，200 Hz 采一次按会读到多次跳变 | 连续 4 次（20 ms）一致才翻转 | 方案书 M11 去抖 ≥20 ms |
| 9 | `c` 键只重标四轴，扳机中位一直是编译期常数 1650 | `c` 同时重标 `trig_center_mv` | 实测中位会偏 |
| 10 | 死区与扳机死区只能编译期改；死区 120 mV 已是 8.3%，超出 M6 的 3—8% 上限 | 死区 75 mV（5.2%）、扳机死区 25 mV；新增 `+`/`-` 串口指令运行时步进 15 mV，钳在 3—8% | M6「3%—8% 可调、默认 5%」 |

**刻意不做的取舍**：
- 扳机**不叠两段折线**（`TRIGGER_CURVE=0`）。M10 要求扳机全行程线性度 ≤3%，折线会直接做坏这条指标。
- 对角推到边时每轴只到 70.7%（合成矢量才满偏）。这是"圆形幅度、方向不偏"的必然结果，不是 bug；若改用"每轴独立满偏"，对角方向会变成方形边界。

**影响**：Flash 962823 B / 73%（v0.7 为 961507 B，+1316 B），RAM 89064 B / 27%（+32 B）。

**验证**：`arduino-cli compile --fqbn esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=cdc,FlashSize=8M,PSRAM=enabled` 通过。**未上板**，环形死区手感、折线拐点是否合适、`bat=` 读数是否 3.3 V 均待实测。

---

### 2026-12-04　版本号与报文注释对齐（无逻辑改动）

**平台**：Arduino / ESP32-S3 + Qt 6
**文件**：`firmware/DWGC_Joystick/DWGC_Joystick.ino`（头部与启动横幅）、`host/DWGC_Host/main.cpp`（头部、第 284 行、窗口标题）

**改前**：代码已含 v0.7 的串扰治理与 v0.3 的 16 B / 五 lane，但 `.ino` 头部与串口横幅仍打印 `v0.6`，`main.cpp` 头部与窗口标题仍是 `v0.2`；`main.cpp` 第 5 行、第 284 行注释写「12 字节」，第 9 行写「三条通道 / T 量程 0~1000」。

**改后**：`.ino` 头部标 v0.7 并补第 4 条改动说明（`readMvStable` 连读 3 次、耗时 ×3、自测 N=70），启动横幅打印 `v0.7`；`main.cpp` 头部与窗口标题改 v0.3，两处注释改「16 字节」，通道说明改「五条通道 / LX·LY·RX·RY ±2100、T ±1100」。

**原因**：版本号与注释漂移会让人拿旧数值套新代码；串口横幅不自报版本时，也无法判断板上烧的是哪一版。

**影响**：只改字符串与注释，不动逻辑。重新全量编译后 Flash 961507 B（原记录 961648 B，差 141 B，同时也补编进了 12-03 22:14 对 `joystick_core.c` 的注释清理），RAM 不变 89032 B。

**验证**：`arduino-cli compile --fqbn esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=cdc,FlashSize=8M,PSRAM=enabled` 通过；`cmake --build host/DWGC_Host/build` 链接通过。

---

### 2026-12-03　ADC 抗串扰：同通道连读 3 次

**平台**：Arduino / ESP32-S3
**文件**：`firmware/DWGC_Joystick/DWGC_Joystick.ino`（新增工具函数 + 5 处调用点替换）

**改前**：六路模拟量各读一次就取用。

```cpp
raw[0] = (float)analogReadMilliVolts(PIN_JOY_X);
raw[1] = (float)analogReadMilliVolts(PIN_JOY_Y);
// ... 其余四路同
```

**改后**：包一层 `readMvStable()`，同一通道连读 3 次，前两次丢弃，只取第三次。

```cpp
static inline float readMvStable(uint8_t pin) {
  (void)analogReadMilliVolts(pin);   // 第 1 次：给采样保持电容充电
  (void)analogReadMilliVolts(pin);   // 第 2 次：继续充
  return (float)analogReadMilliVolts(pin);  // 第 3 次：取用
}
```

替换点共 5 处：采样回调里 6 路、上电标定 20 次循环、滤波器初值 `raw0[4]`/`raw0[5]`、单次耗时自测循环。

**原因**：KY-023 是 10 kΩ 电位器，源阻抗高。ESP32-S3 的 ADC 单次采样窗口内，采样保持电容充不到源电压，会把上一通道的残留电压带进来——表现为推动一个轴时，相邻通道读数跟着跳。连读 3 次相当于给电容多两个采样周期，能显著压低跨通道串扰。代价是单路耗时约 ×3。

**影响**：

- 单次采齐 6 路耗时随之接近三倍。原来实测 303 µs，改后需重新测量；5 ms 周期内仍有余量，但要重算。
- 耗时自测的循环次数从 `N=200` 降到 `N=70`，否则 setup 阶段会多耗约 100 ms。
- 自测必须与实时采样用同一个读法，否则统计值会偏小 3 倍——这一点写进了代码注释。

**验证**：`arduino-cli compile` 通过，Flash 961648 B。（串扰改善幅度待上板实测，需记录「单轴推动时相邻通道的跳变量」前后对比。）

**遗留**：core 3.3.10 的 ESP32-S3 没有 `analogSetClockDiv()`，采样窗口无法从软件层加长。若串扰仍不达标，下一步只能走硬件——ADC 引脚对 GND 并 100 nF。

---

### 2026-12-02　固件 v0.6：采样搬到 esp_timer ＋ 算法抽层 ＋ HID 复合设备

**平台**：Arduino / ESP32-S3
**文件**：`DWGC_Joystick.ino`、新增 `joystick_core.c/.h`

**改前三处问题**：

1. 采样在 `loop()` 里轮询，被 UDP 发送、串口打印挤占，周期不稳。
2. 信号处理与 Arduino API 混在一起，无法脱离硬件做单元测试。
3. 只有 UDP 一条输出，插上电脑不被识别成手柄。

**改后三处结构**：

1. 采样改由 `esp_timer` 5 ms 周期回调驱动，`loop()` 只做上报与统计；抖动由固件每秒自测打印，不靠估算。
2. 信号处理全部抽到 `joystick_core.c`，纯 C、只依赖 `math.h`，可在 PC 上单独编译测试。
3. 新增 TinyUSB 复合设备：CDC 串口与 HID 手柄共存，同一根 OTG 线上既能打 CSV 又能当手柄。

**原因**：任务书要求 200 Hz 采样与 100 Hz 上报；M12 的端到端延迟预算里，采样等待占 2.5 ms，轮询方式给不出这个确定性。算法抽层是为了「同一份实现既跑固件又跑测试」，避免固件里一套、报告里一套。

**验证**：编译 961459 B（73%）、RAM 89032 B（27%）；实测采样 200 Hz（dt 均值 5000 µs）、上报 100.0 帧/s。

**副产品**：滤波参数改为「由 τ 反算 α」（`FILTER_TAU_MS 7.0` → α≈0.510），消除了此前代码手填 `EMA_ALPHA 0.35` 与文档写 τ=23 ms 的口径冲突。

---

### 2026-12-01　引脚重排：I2C 从 GPIO8/9 挪到 16/17

**平台**：Arduino / ESP32-S3
**文件**：`pins.h`

**改前**：OLED 占 GPIO8 / GPIO9。
**改后**：OLED 挪到 GPIO16 / GPIO17，腾出 ADC1 的 CH7 与 CH8。

**原因**：四轴改造后模拟量需求从 4 路涨到 6 路，ADC1 通道变得紧张。GPIO8/9 属 ADC1 范围，被 I2C 占着等于白白浪费两个模拟通道。I2C 不受「必须走 ADC1」的限制，挪走代价最小。

**影响**：`pins.h`、`docs/接线表.md`、`项目配置指令.md` §2 三处必须同步，漏一处就会出现「代码接 16、接线图写 8」的错。

> **本条已于 2026-12-04 整体回退，原因记在这里，避免后人重踩：**
> 1. "I2C 占用 ADC 通道"这个理由**本身是错的**——I2C 是数字外设，不消耗 ADC 通道。六路模拟用的是
>    CH0/1/3/4/5/6，CH7/CH8 从来没有被需要过。
> 2. 选中的 GPIO16 是**板载 WS2812 RGB 灯的数据脚**（丝印 `RGB` / `IO16`，内部上拉只能抬到约 1340 mV，
>    碰触会点亮灯）。OLED 的 SDA 接上去会与灯的数据线互相干扰。
> 3. 结果：v0.8 把 OLED 退回 GPIO8/9（也是 ESP32-S3 Arduino 的默认 I2C 脚）。
> **教训**：换引脚前先查"这个脚上是否已经有板载器件"，再看功能分类，不要只看通道编号。

---

## 4 跨平台契约

改一处不同步，故障现象往往指向错误的方向，所以单列。

| 契约 | 涉及位置 | 不同步的后果 |
| --- | --- | --- |
| 报文 16 B、小端、字段顺序 | `config.h`（`PACKET_SIZE`）→ `.ino` 的 `Packet` 结构 → Qt `main.cpp` 的 `Packet` + `static_assert` → `tools/udp_recv.py` 的 `struct.unpack` 格式串 → `README.md` 报文表 | 轴值错位、数值离谱；Qt 侧 `static_assert` 会在编译期拦下长度不符 |
| UDP 端口 4210 | `config.h` → `.ino` 的 `udp.begin/beginPacket` → Qt `drainUdp()` 的绑定端口 → `tools/udp_recv.py` | 收不到包，或收到但被当杂包丢弃 |
| 轴量程 ±2000 / 扳机 ±1000 | `joystick_core.h`（`JS_AXIS_FULL`）→ `config.h`（`TRIGGER_FULL`）→ Qt 绘图量程（±2100 / ±1100） | 波形顶格削平，误判为摇杆满偏不足 |
| HID 轴宽 int8 ±127 | Qt 无关；`config.h` 的 `HID_AXIS_FULL` → `.ino` 的 `js_to_hid` 调用 | 写入超范围值，手柄轴乱跳 |
| 串口 CSV 9 列序 | `.ino` 的 `printf` 格式串 → `tools/udp_recv.py`、`serial_bridge.py` 的列索引 → 数据记录文档表 2 的列名 | 统计脚本按错列取数，数字全错但看起来正常 |
| 数据帧 / 心跳帧分流 | 两帧同端口 4210，靠首字节 magic 区分：`0xA5` = 数据（16 B），`0xA6` = 心跳（16 B）。上位机与 `tools/udp_recv.py` 必须先判 magic 再决定按哪个结构体解析 | 把心跳当数据解析，波形上出现 100 ms 一次的毛刺，且 `seq` 忽大忽小 |
| 心跳帧字段 | `.ino` 的 `Heartbeat`（magic/id/seq/uptime_ms/rail_mv/bat_low/mode/clients/drift/flags/rsv，共 16 B，packed） | 字段错位，`rail_mv` 读出天文数字 |
| ack 帧 | 上位机 → 设备，2 B：`{0xA7, 0x01}`（magic + 版本）。`host/main.cpp` 的 `ACK_MAGIC`、`tools/udp_recv.py` 的 `ACK`、`config.h` 的 `ACK_MAGIC` 三处必须一致 | M15 断线判定失效：固件永远收不到 ack，退回 3 s 兜底，指标不达标且表现为"断线反应慢" |
| 引脚定义 | `pins.h` → `docs/接线表.md` → `项目配置指令.md` §2 | 接线图与代码不符，按图接线读不到数 |
| NVS 键集合与格式版本 | `config.h` 的 `PARAM_VERSION` → `.ino` 的 `saveParams()` / `loadParams()` 键表 | 改字段集合但忘了 `PARAM_VERSION+1` → 读到错位的旧数据，表现为"校准完还是跑偏"，且怎么重标都没用 |
| I2C 引脚与地址 | `pins.h`（`PIN_OLED_SDA/SCL`）→ `config.h`（`OLED_I2C_ADDR`）→ `docs/接线表.md` | 屏不亮，或扫不到设备（地址跳线 0x78/0x7A 对应 0x3C/0x3D） |
| OneNET 接入（产品 ID / 设备名 / 密钥 / 物模型标识 / topic） | 控制台（产品 `ISUd4u5eWs` / 设备 `DWGC-01`）→ `config.h` 的 `ONENET_PID` / `ONENET_DEVID` / `ONENET_PASS` 与四个 topic 宏 → 物模型属性 `cfg_archive`（string/256/rw）+ `fw_ver` + 事件 `ev_boot` → 报告 2.3.3 与 3.2 → `docs/OneNET接入速查.md` | topic 或物模型标识对不上：终端显示已连上但收不到下发；**12-14 起三元组按现状写在 `config.h`（与「只存 NVS」相反），公开仓库前必须抽走** |
| 档案 blob（92 B，184 位小写 hex） | `config.h`（`ParamBlob` / `PARAM_VERSION`）→ `.ino` 的 `fillBlob()` / `onenetPublishArchive()` / `onenetOnMessage()` → `tools/blob_decode.py`（离线解码校验）→ `_t/m33_archive_A.txt` | 字段顺序或 `PARAM_VERSION` 变了却没同步解码脚本：CRC 校验失败、导入被拒，日志只会打 `bad crc`，看起来像"云端坏了" |
| 参数帧 0xA8/0xA9（8 B） | `config.h`（`PARAM_REQ_MAGIC` / `PARAM_RSP_MAGIC` / `FW_VER_NUM`）→ `.ino` 的 `handleParamReq()` 字段 switch → `android/DWGC_Mobile/udpclient.cpp` 的 `Field` 枚举 → `项目配置指令.md` §3 | 字段号或字节序对不上：App 显示旧值、写死区被拒（result=1/2），串口只打 `# app: set ...`，容易误判成“手机没连上” |
| 手机 peer 补发 | `.ino` 的 `g_peerIp/g_peerPort/g_peerMs` + `udpSendTelemetry()` → `PEER_TIMEOUT_MS`（5 s）→ App 每秒 `0xA8` 保活 | peer 过期或 App 不保活：手机只能收到参数应答、收不到 `0xA5/0xA6`，界面轴值不动但连接显示正常 |
| 体感帧 0xAA（6 B） | `config.h`（`VIBE_MAGIC 0xAA` / `VIBE_SIZE 6` / `VIBE_FRAME_MS 100`）→ `.ino` `vibeUpdate()` 组帧 → 抓包脚本按首字节分流（`_t/vibe.csv` 列 `t_ms,magic,len,seq_or_byte,payload_hex,pitch,roll,omega,status,rsv`） | 与 16 B 主帧（0xA5）/心跳（0xA6）同端口 4210，只能按 magic 分流；pitch/roll 是 int8 度、omega uint8 °/s、status bit0 倾角饱和 / bit1 甩动。改了字节序或字段长度，抓包脚本与 App 会解错 |
| AP 信道（`WIFI_CHANNEL`） | `config.h` → 测试前置文档（`docs/测试手册.md` T11「手机连 DWGC-AP」、`README.md` §7、`项目配置指令.md` §4）→ 报告里 M2/M14 的「当时信道」注记 | 12-16 起为 **ch1**（v0.9.42）。改了信道不更新前置说明，复现者按旧的 ch11 口径对比会得出错误结论；ONENET 开启时 APSTA 下信道跟随 STA 热点，不受此常量控制 |

---

## 5 已知问题与待办

| # | 类型 | 内容 | 处置 |
| --- | --- | --- | --- |
| 1 | 已收口 | `main.cpp` 第 5、284 行注释「12 字节」、第 9 行「三条通道 / T 0~1000」 | 12-04 已改为 16 B 与五通道 ±1100；`.ino` / `main.cpp` 版本号同步 |
| 2 | 已收口 | `项目配置指令.md` §0 残留「12 字节定长报文」 | 12-03 已修，12-04 复核全文无残留 |
| 3 | **口径已重述** | 方案书 M26 原写「轴 16 bit」，但 TinyUSB 内置 `USBHIDGamepad` 描述符是 int8 轴（源码 `int8_t _x/_y...`，`send()` 全 `int8_t`），且**任务书本身没有规定 HID 位宽** | 12-04 已把 M26 改为「HID 轴 8 bit / UDP 数据流轴 16 bit」，两条通道分工写明：UDP 是 16 bit 主数据链，HID 是免驱演示。不再作为未达标项 |
| 4 | **部分收口** | 方案书 M22 要求校准耗时 ≤30 s（四轴各 5 点、扳机 3 点）。v0.9 改为**零点 + 极值**：零点取当前帧，极值由采样回调持续累计（玩游戏的过程就在采），`c` 一键写入 | 仍不是严格的"五点"。原理局限要写进报告：极值法只校端点与零点，不校中间非线性；电位器若中段非线性大，需退回多点标定 |
| 5 | 已收口 | ~~M28 休眠 / M21 断电保存未实现~~ | 12-04 v0.9：`Preferences` 存 24 项（M21）；**30 s 待机（对齐 M28 原文）+ 15 min `deep_sleep`**（M28）。「无操作」只认摇杆/按键动作，串口 `s` 可整段关掉待机逻辑 |
| 6 | 已收口 | ~~M24 漂移报警未实现~~ | 12-04 v0.9：静止样本 5 s 慢平滑，偏 60 mV 持续 60 s 置警，随心跳上报 |
| 7 | 能力边界 | HID 描述符是 int8 轴，分辨率只有 ±127；`js_to_hid()` 量化比 2000/127 ≈ 15.7，即 \|轴值\| < 8 会被量化为 0 | 该二次死区只占满量程 0.4%，远小于 75 mV 的主死区，可接受；据实写 8 bit，不解释成「精度够用」 |
| 8 | 已重测 | 扳机跨度：12-04 实测仅 527 mV（1348—1875 mV）；**12-08 的 `c`/`e` 标定实测 0—3135 mV**（中心 1638 mV，跨度 −1638/+1497），527 mV 是 12-04 接线未稳时的读数 | `TRIGGER_SPAN_MV` 仍写 1450 占位，是否改成实测 −1638/+1497 待定；极值校准已能自动写入 |
| 9 | 待实测 | 串扰连读 3 次后，单次采齐 6 路耗时未重测 | 上板读 `cost=` 字段回填本节 |
| 10 | 已收口 | ~~UDP 心跳（M18）、断线判定与重连（M15—M17）未实现~~ | 12-04 v0.9：心跳帧 0xA6 / 100 ms；**上位机回 2 B ack（0xA7），固件 100 ms 判一次、300 ms 超时即断线（M15 达标）**；轴值回中；ack/客户端回来即恢复（M16/M17 靠上位机重连实测）。只差上板抓包记录 |
| 11 | 已收口（12-12） | 右摇杆与电量分压已接上并有数据；**OLED（GPIO8/9）已点亮**，状态页正常显示五轴数值与链路状态，M21/M25 可引用；WS2812 四色灯同样在板载验证 | 原先 §5 判据保留作排障用：`# oled: not found` 先查 I2C 地址跳线与 SDA/SCL 反正，`# oled: ok` 悬空时也会假阳性、只认屏是否点亮。**12-12 补充**：OLED 每 500 ms 整屏刷新会卡主循环约 25 ms，v0.9.19 已搬到 core 0 任务 |
| 12 | **口径已重述** | 方案书 M27 原写「4.6 V ±0.1 V 低电量告警」，分压接 3V3（LDO 恒定）时不可实现 | 12-04 已把 M27 改为「3V3 轨 <2.9 V 判供电异常（可测供电中断，不可测 4.6 V 级跌落）」，并写明若要真电量需换 100 kΩ/20 kΩ 分压直接接电池/5V 排针，届时把 `VBAT_SRC` 置 1 |
| 13 | **已收口（12-12）** | 深度休眠唤醒曾真失效：S3 深睡关闭数字域内部上拉，按键是纯 `INPUT_PULLUP`、无外部电阻，睡眠瞬间悬空变低 → EXT1 `ANY_LOW` 立刻判成按下，实测“睡 1 秒就醒”；C 键 GPIO47 也不在 RTC 域 | v0.9.23 进睡前 `rtc_gpio_pullup_en()` 把 A(18)/B(21) 上拉切进 RTC 域（约 45 kΩ），实测 `o` 后 83 s 无设备枚举、按 A 正常唤醒、NVS 标定不丢。**代价**：两路上拉合计多约 150 µA，深睡电流未实测，报告须写“理论约 0.15 mA 量级”而非“≈10 µA” |
| 14 | **已收口（12-15）** | ~~报告第四层已按 OneNET 旁路托管定稿，但固件无 MQTT、无拉包逻辑~~ | ①②12-14 落地：一条属性 `cfg_archive`（92 B 带 CRC16）承载当前档案，串口 `E` 导出、平台下发即换机恢复（143 ms / 6.9 s）。③ **原写「OTA 不做（不在七项内）」是错判**——任务书 2(4) 正文要求「保存多套配置与升级包，支持换机恢复与升级异常回退」。12-15 已全部做完：四套 `cfg_p1..p4` + `cfg_type`（v0.9.32/33/34）、OTA 双槽 + CRC32 校验失败不切换 + 串口 `R` 回退（v0.9.35—37），三段实测通过。升级包托管在电脑 HTTP 服务，云端只存元信息；三元组仍写在 `config.h`，公开仓库前须抽走；验收固件用 `-DONENET_ENABLE=0` 回纯 AP |
| 15 | 已收口 | ~~Wi-Fi 限功率 11 dBm 的改动待验证~~ | **2026-12-07 撤销**：`WifiDiag` 在 20 dBm 满功率 + 电脑 USB 供电下连跑 10 min 30 s，`boot#` 恒 1、零复位，12-05 的「稳压器过流」归因不成立，限功率已从 `setup()` 撤除并重编为 v0.9.1（1021625 B / 77%、RAM 90764 B / 27%）。若再现复位，按 `mode(AP)` → `setTxPower(11 dBm)` → `softAP` 顺序临时降功率并记录当时电源/线材 |
| 16 | 待复现 | 12-05 的 `rst:0x1 (POWERON)` 复位循环**触发条件未复现**（哪根线、哪个口、哪版固件都未留下组合） | 只记「偶发、条件相关」，不得写成通用结论；再出现时先跑 `WifiDiag` 记 `boot#` 曲线与当时的电源/线材。**12-09 补充**：`pyserial` 打开 CH343 端口会瞬时拉低 DTR/RTS 触发一次 `rst:0x1 (POWERON)`，`alive_watch.py` 的 `dtr/rts=False` 在 `open()` 之后才设置，挡不住这一下；反复 open 的串口工具可制造 0.8 s 级复位循环，优先按「主机串口工具」排查，再查电源 |
| 17 | 已收口（12-08） | ~~板子未接任何模块、按 `c` 会把噪声写进 NVS~~ | 12-08 已接上左右摇杆、扳机、电量分压与三键，`c` 的写入值有了物理依据（中心 L1627/1628、R1644/1605、T1638 mV）；OLED 仍未确认，但 OLED 不参与校准 |
| 18 | 待补 | v0.9.3 的编译占用没有留档（`firmware/_build_v10` 只有 bootloader，没有 app bin） | 下次编译把 `Sketch uses` 与 `Global variables use` 抄回 §3 的 2026-12-08 条目，并补进数据记录表 6 |
| 19 | 待办 | 左摇杆的 `e` 极值标定没采到行程：`# ext LX: span 102 mV < 200`、`# ext LY: span 108 mV`，退回标称 0/3100；可同一天的扫描里左摇杆明明能打到 ±2000 | 重做 `e`：逐轴推到底并停留 ≥0.3 s，等日志出现 `# ext LX: 0..31xx mV` 再按 `c` 写 NVS；否则左摇杆仍按标称量程映射，端点精度依赖标称值而不是实测 |
| 20 | 待办 | `tools/udp_test.bat` 15:28 那次 0 包：`_t\udp_log.csv` 只有表头 | 复跑前先 `ipconfig` 确认本机拿到 192.168.4.2；固件切到 UDP 模式；必要时临时放行防火墙 4210 入站，逐项排除 |
| 21 | 已收口（12-09） | 烧录后热点完全搜不到，一度误判为 PA/天线损坏 | 根因是 NVS WiFi/AP 配置损坏；`erase-flash` + 重烧后 AP 恢复（93—97%）。判据：先看 `AP_START`，再用 STA 反向连接证明射频正常，最后擦 NVS；不要先换板。详见 §3 2026-12-09 条 |
| 22 | 已收口（12-12） | ~~`g_idleEn` 现为 0（排查期关闭待机）~~ | v0.9.13 改回 1；30 秒触发 `# idle: standby` 已复现。**12-12 补齐后半段**：15 min 自动进深睡与按 A 唤醒均已实测通过（v0.9.23），见第 13 项与 §3 2026-12-12 条 |
| 23 | 使用注意（12-12 现状） | 主固件按 `CDCOnBoot=cdc` 编译，`Serial` 走原生 USB CDC（VID_303A，`COM16`），CH343 的 `COM14` 只能烧录、看不到日志也收不到命令 | 抓日志/标定插原生 USB 口；烧录可走 `COM14`，或按住 BOOT+RST 进下载模式后走 `COM15`（原生口在下载模式下会枚举为 `USB JTAG/serial debug unit`），烧完用 `esptool --before no-reset --after watchdog-reset` 复位回应用。**注意**：原生口跑 TinyUSB 时不响应 esptool 自动复位，直接 `upload -p COM16` 会报 `No serial data received` |
| 24 | 已收口（12-10，12-12 二次修正） | 待机（M28）实测永远进不去：`g_idleEn=1` 也没用 | 根因是活动判据"轴值非 0 即算操作"，而扳机静止残差实测 −8（中位漂移约 37 mV > 25 mV 死区），每 5 ms 刷一次计时。v0.9.14 改 `ACTIVITY_MIN=16`。**教训：先怀疑判据，别先怀疑开关**。**12-12 复现**：`ACTIVITY_MIN=16` 仍不够——零点漂 25 个码值后静止残差 −25…+30 越过它；且扳机通路慢漂（映射 82—137）没有死区遮挡，单独就打死待机。v0.9.20 抬到 60、v0.9.21 加 `ACTIVITY_MIN_TRIG`、v0.9.22 改连续 3 拍判据后才通过 |
| 25 | 已收口（12-10） | OLED 五轴恒 0，看着像推杆失灵（ADC 与 CSV 一直正常） | `oledDraw()` 画的是断链回中后的 `pkt.*`，裸板无客户端时全 0。v0.9.9 改读环形缓冲原始值。与 12-08 串口 CSV 同源，当时只改了一处 |
| 26 | 已收口（12-10） | 扳机 `TRIGGER_INVERT=1` 时推到底提前饱和、另一侧到不了满偏 | 两侧行程不对称（1646 / 1469 mV），跨度不能按翻转后的符号选。v0.9.11 改为按电压物理方向选侧；极性最终定 `TRIGGER_INVERT=0`（推下电压升高） |
| 27 | **新风险（12-10 事故）** | 模块 3V3/GND 脱开后五路模拟输入同时悬空读到 3135 mV，此时按 `z` 会把悬空值当中位写进 NVS，重启后整机标定全废 | v0.9.15 已加三重校验（读槽/写前/赋值前），实测三处都拒绝并回落 `cfgB`。**排查口诀：五路同时 3135 而 VBAT 正常 = 悬空，先查线再标定**；`v` 命令可现场取证 |
| 28 | 使用注意（12-10） | 串口开端口时的杂散字节可能被当成单字符命令执行，曾把待机总开关 `s` 误关，导致"待机测不出来"假象 | 排查待机/模式问题先看横幅 `idle=`/`tinv=`/`axinv=`；若确认被误切，按一次 `s` 恢复（复位也会恢复默认） |
| 29 | **未达标并已定稿（12-14）** | M14 5 m 丢包：12-11 中位 1.00%（0.29 / 1.00 / 6.33）；**12-14 十七轮复测中位 20.92%**（5 m 三轮 20.92 / 27.74 / 20.30），同板 1 m 十三轮 0.38—40.34%。目标 ≤0.5% | **定性为同频干扰（ch11 七个邻居 AP）+ 偶发射频卡死态**（AP 从扫描列表消失、只有 EN 硬复位能救），关 11n 的 A/B 无改善（8.36/9.05%）。**不再改固件换协议、不再夜测**；报告按「能力 0.13—0.172% / 环境 20.92%」两段写，见 `docs/M14_AP连接稳定性定位分析.md` |
| 30 | **硬件现象（12-12）** | 扳机通路慢漂：raw 两分钟内 1656→1831→1886 mV，映射残差 82—137 游走。摇杆有 75 mV 圆形死区遮挡，扳机没有 | 已用 `ACTIVITY_MIN_TRIG=300` 兜住（约 2 倍余量）。**报告必须写**：这是第三只 KY-023 取 RY 轴的硬件特性，不是固件问题；残差涨过 300 待机会再次失效，届时按 `z` 重取中位。是否换电位器/加下拉另议 |
| 31 | 已删除该子项（12-14） | 深睡电流**从未实测**（无 µA 表），早期文档“≈10 µA”是芯片手册值；v0.9.23 又加了 RTC 上拉（约 45 kΩ × 2 ≈ 150 µA） | 12-14 决定**删除「休眠 ≤50 mW」子项**（USB 表 A 档 10 mA 一格，50 mW 在 5.1 V 下仅 9.8 mA，判据压在分辨率线上；两个 Type-C 不能同插、无法串表）。报告口径固定为“未实测；理论静态电流约 0.15 mA 量级”，`config.h` 第 111 行注释里的“约 10 µA”属旧口径，不得引用 |
| 32 | 待办（12-14） | **版本号未升**：M33 改动已烧进板子，但 `.ino` 头部、启动横幅、OLED 仍报 v0.9.27，而 `config.h` 新段落注释写「v0.9.28」 | 12-17—18 与 M32 同批统一升 v0.9.30，三处一起改；在此之前引用一律写「v0.9.27 + M33 改动」 |
| 33 | **已收口（12-17，v0.9.46）** | `ONENET_ENABLE` 默认值已改为 **0**（纯 AP 验收固件口径）；需要 M33 云端测试时显式 `-DONENET_ENABLE=1` 单编，APSTA 会跟随热点信道 | `config.h` 第 171–172 行 |
| 34 | **新风险（12-14）** | 深睡 600 s RTC 兜底唤醒不判唤醒原因：定时一醒就完整重启、重开热点、再等 900 s 才睡，实测「睡 10 min / 醒 15 min」（17:25:15 进睡、17:34:56 醒 = 581 s），均值约 420 mW | 修法约 6 行：`setup()` 开头判 `esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_TIMER` 直接再睡。排 12-17—18；在此之前报告不得把深睡值当待机功耗 |
| 35 | 优化项（12-14） | 深睡唤醒 **837 ms**（845/825/837），超「≤300 ms」判据；ROM 启动占 276 ms，物理上做不到 300 ms | 删 `setup()` 里 `Serial.begin()` 后那句 `delay(300)`（UART0 不需要）可压到约 545 ms，随 12-17—18 重编一起做；报告列「已知限制」 |
| 36 | 使用注意（12-14） | M21 写盘测试**绝不能用 `c`**：`c` 会连极值一起覆盖，把标定做坏（12-13 已踩过一次同源事故） | 测写盘用 `+/-` 死区步进触发（12-14 的 15.0/26.4 ms 就是这么测的），测完恢复 dz=116 mV；当前 `cfgB seq=30` |
| 37 | **待用户决定（12-14）** | OneNET 三元组（产品 ID / 设备名 / 密钥签发的 token）明文写在 `config.h`，链路 1883 未加密 | 公开仓库前必须抽走或改写为占位符；报告写明「未启用 TLS，因 Flash 余量约 260 KB 顶不下 mbedtls」 |
| 38 | **已修（12-15）** | `x` 阶跃自测**首行 `el_us` 溢出**：`g_stepT0Us` 在采样任务取完 `now` 之后才赋值，第一拍算出负数被当成 uint32，打出 `4294966514` | v0.9.31 已加 `if (el > 0x80000000UL) el = 0;`，编译通过，待烧录后复验 |
| 39 | **已修（12-15）** | `x` 结束**无条件 `csvOn = true`**：先 `q` 关掉 CSV 再跑 `x`，10 s 后 CSV 又被打开，串口继续刷屏 | v0.9.31 已改「记原值 → 还原」，结束行打 `csv=on/off` 实值，待烧录后复验 |
| 40 | **已修（12-15，口径变更）** | `E` 导出的是「当前生效中位」`g_cal.off_*`，其中含本次上电的自动零点跟踪量 `g_zeroAdjust`（±几 mV），所以**每次导出 crc 都不同**（12-15：486E → 0963），云端快照不是可复现的落盘值 | v0.9.31 已改取 `g_zeroBase`（纯落盘零点）。**烧完必须按一次 `E`**，让云端跟上新口径；此前 crc 不再可比。报告与手册统一按「快照 = 落盘标定值」写 |
| 41 | **已修（12-16 深夜）** | 版本号不一致：工作区 `.ino` 头部、横幅、OLED 三处曾仍是 v0.9.42，而 `config.h` 已改 v0.9.43 | 已把四处版本串统一为 **v0.9.43** 后增量重编并烧板：`_build_v0943/DWGC_Joystick_v0943.bin` 1,178,928 B（SHA256 `7DE7E313…5A71`），COM15 `Hash of data verified`；`y` 输出 `ofs=0.0/0.0` 证实新版在板 |
| 42 | **待拍板（12-16）** | v0.9.41 把 WiFi 发射功率限到 11 dBm（`setup()` 与 `w` 两处），与 12-07「撤销限功率、保持 20 dBm」的旧结论方向相反 | 两次场景不同：12-07 单板 USB 供电复测 10 min 无复位；12-16 是板子与手机充电共用 USB 根集线器、20 dBm 峰值把 5 V 拉塌。**交付固件是否保留 11 dBm 待用户拍板**；M14 的丢包数字是 20 dBm 下测的，报告引用时注明 |
| 43 | **已收口（12-17 复抓通过）** | 12-16 `_t/vibe.csv` 曾因 PC 无线丢包只统计到 5.97 帧/s（AA:A5=10.13:1，节拍成立）；12-17 10:42 在 v0.9.44 / ch11 下用户手动连 `DWGC-AP` 复抓 20.0 s：**A5 2000 条（99.99 fps、丢包 0.0%）、AA 199 条（9.95 fps）、A6 199 条（9.95 fps）**，逐秒 AA 中位 10、AA:A5=0.0995（设计 0.1000），脚本判「✅ 通过：收包约 10 帧/s，且 0xA5 丢包 ≤5%」 | 证据 `_t/t10_recheck_20261217_104225.summary.txt`、`_t/t10_recheck_20261217_104225.csv`；绝对 10 帧/s 确认，`VIBE_FRAME_MS` 不用改 |
| 44 | **已复测（12-16 深夜）** | v0.9.43 体感零位/陀螺零偏此前未烧板、无实测；旧版静止读数 pitch −8 / roll +14（`_t/vibe.csv` 首条 `aaf80e010000`） | 已烧板并实测：`p` 重启静止校零偏后平放 `pitch=-1.2° / roll=+0.4°`、`g=-0.2/-0.4/-0.2 dps`、`|w|=0.5`；X 箭头朝下立起 5 次 `pitch=-89.3/-89.3/-89.2/-89.2/-89.3°`（误差 ≤0.8°，通过）；`Y` 得 `ofs=-2.5/+0.8` 后 `y` 回读 pitch 0.1~0.5° / roll −0.2~0.1°（仅 RAM）。证据 `_t/t10_vibe_y_20261216.log`。注意上电时模块需静止，否则残余 3~4 dps 把 pitch 拉偏约 1.5° |
| 45 | **测试坑（12-16 夜）** | T10 体感抓包首轮 150 s **一包未收到**（`_t/t10_vibe_run1_20261216.csv` 仅表头，stdout `A5=0 A6=0 AA=0`）：电脑 WLAN 被系统/驱动自动切回校园网，`_t/t10_wlan_guard.log` 显示 4 分钟内 20+ 次 `switch from= -> DWGC-AP` | 抓 0xAA 前先把电脑 WLAN 固定连 `DWGC-AP`、关「自动切换/漫游」；抓到有数据的 `_t/vibe.csv` 是之后重连成功那一段（419 条 AA） |
| 46 | **已收口（12-17 晚）** | T11 ③ 参数闭环与异常项已全部实测通过，M32 改判**达标**；证据 `_t/m32_param_20261217_2001/T11③_验收记录.md`（断电变红 1.169 s、切移动数据恢复、空档案 code=3、重启后参数保留）；测后串口 `S` 恢复四套出厂预设并回档案 2 | M32 台账行已更新为达标 |

---

## 6 追加日志

| 日期 | 变更 |
| --- | --- |
| 2026-12-03 | 建立本文，录入固件与 Qt 双平台基线，补记 12-01 至 12-03 的三次改动 |
| 2026-12-04 | 版本号与注释对齐（固件 v0.7 / 上位机 v0.3 / 报文 16 B），重编 961507 B、RAM 89032 B |
| 2026-12-04 | **v0.9 任务书七项补齐**（双模可切换 / 心跳 / 断线回中 / 零点+极值 / 漂移检测 / OLED+RGB 电量与本地提示 / 待机与深度休眠 / NVS 持久化），重编 1018479 B、RAM 90888 B；新增依赖 `Adafruit SSD1306`；§5 第 3、5、6、10、12 项口径重述或收口，新增第 13 项休眠唤醒风险 |
| 2026-12-04 | **v0.9 收口 ack 与 M28 口径**：固件加 ack 接收（`0xA7`）+ 链路判定改 100 ms 周期 / 300 ms 超时，`IDLE_SLEEP_MS` 120000→30000，新增串口 `s` 键与统计行 `link=`/`ack=`；上位机升至 **v0.4**（回 ack + 链路状态栏），`tools/udp_recv.py` 升至 **v0.3**（回 ack）。重编 1018955 B、RAM 90904 B |
| 2026-12-04 | **v0.8 原理性修正 10 项**（mV 空间环形死区 / 两段折线 / ADC 饱和基准 / 沿方向求 r_max 满偏 / 死区分母 / OLED 回 GPIO8·9 / 电量告警 / 按键消抖 / 扳机中位重标 / 死区可调），重编 962823 B、RAM 89064 B；§5 补记 M26·M22·M21·M24·M27 五项指标未达标 |
| 2026-12-05 | **限 Wi-Fi 发射功率 11 dBm**（`mode(AP)` → `setTxPower(WIFI_POWER_11dBm)` → `softAP`），修复每 0.8 s 一次的 `rst:0x1 (POWERON)` 复位循环（根因是起振峰值顶进板载 3V3 稳压器过流保护，非供电不足）；未重编译、未复测，§5 增第 15 项。同日新增 `firmware/WifiCheck/` 与 `tools/` 五个排查脚本（alive_watch / extract_sch / render_sch / sch_spans / annotate_board） |
| 2026-12-06 | **报告口径回调（代码未动）**：第四层由「本地 JSON 替代云平台」改为「OneNET 旁路托管 + 本地双副本兜底」，报告 14 处（9 段 + 表 1.1 行 + 表 2.3 行 + 表 3.1 两行 + 图 2.1）；`项目配置指令.md` §0 的「不做 MQTT/OneNET」收窄为仅对主链路成立；§4 增 OneNET 接入契约、§5 增第 14 项 |
| 2026-12-07 | **v0.9.1 撤限功率改回满功率**：`WifiDiag` 复测（20 dBm + USB 供电 10 min 30 s，`boot#` 恒 1、零复位、`STA JOIN`/`DHCP OK`/`rssi −37 dBm`）推翻 12-05 的「稳压器过流」归因；版本号三处改报 v0.9.1，重编 **1021625 B / 77%、RAM 90764 B / 27%**；新增 `firmware/WifiDiag/`，`WifiCheck` 停用；§5 第 15 项收口，新增第 16、17 项 |
| 2026-12-08 | **v0.9.2 串口 CSV 改打原始轴值**（`s.x..s.trig`，脱离断线回中）→ **v0.9.3 HID 变更判据并入按键位**（`btns != hBtn`）；两次改动均只动 `loop()` 两处与版本号，`config.h` 未动。上板验证：14:30 `_t\sweep_full.log` 四轴 −2000…+2000、扳机 −1000…+1000、`cost=907 µs`；编译占用未留档。同日新增 `tools/udp_test.bat`（0 包，原因未定位）；§5 第 8、11、17 项更新，新增第 18—20 项 |
| 2026-12-09 | **v0.9.4 / v0.9.5**：`softAP()` 返回值与 `# ap:` 回读可见，新增串口 `w` 重试热点；`g_idleEn` 临时置 0 关待机。**WiFi 热点搜不到定位为 NVS WiFi/AP 配置损坏**：`erase-flash` + 重烧后 AP 恢复（WifiDiag 93%、主固件 97%）；反向 STA 连接 `GOT_IP 10.77.105.111` 证明 PA/天线正常。**NVS 被清空，标定需重做 `c`/`e`**；新增 `_t` 三份日志，§5 增第 21—23 项 |
| 2026-12-10 | **v0.9.6 加固 NVS**（`persistent(false)` / `p` 急救 / 双槽 cfgA·cfgB + CRC16 + 序号 / 轨压 <3.0 V 拒写）；**v0.9.7 试 ch11 失败**（本机 AX201 无法关联，手机可连），信道退回 1；**v0.9.8** 加 `WiFi.setSleep(false)`、无客户端 10 Hz 自适应、`endPacket` stall 统计。重编 1,026,063 B、RAM 90,864 B |
| 2026-12-10 | **丢包口径修正**：16.31% 那轮复核判定不可直接当空口丢包率（73.2% 相邻帧 <0.5 ms 的攒批吐出、22.1% 同毫秒 seq 跳变、6 次静默里 4 次设备未发）。`udp_recv.py` 升 v0.4（单调时钟 + `t_mono_ms`、2 MB 收缓冲、收发线程分离、归因分类）；`link_test.ps1` 修掉变量定义顺序 bug（`$netsh` 等在 14 行先用）并新增 `wlan_<tag>.log` 逐 10 s RSSI。报告见 `docs/UDP首轮完整数据复核.md` |
| 2026-12-10 | **标定重做 + 1 m 复跑**：五通道满量程（LX 54..3135 / LY 45..3135 / RX 10..3135 / RY 8..3125 / TRIG 20..3135 mV），中位 L 1648/1648、R 1670/1638、T 1666，`cfgB seq=4`。1 m 丢包 **1.24%**（6,517 帧 / 69.79 s，同毫秒 40 + 真断流 42，`stall=0`），历史 59.28%→35.40%→16.31%→1.24% |
| 2026-12-10 | **v0.9.9—v0.9.15 十版连改**：OLED 改读原始值（`pkt` 断链归零）、极性 `JS_AXIS_INV_MASK=0x05` 与 `TRIGGER_INVERT=0`、`js_trigger_out` 跨度选侧、`g_idleEn=1`、`ACTIVITY_MIN=16`（待机终于能进）、`calSane()` 三重防呆 + `t/z/v` 三个命令。重编 1,027,867 B、RAM 90,872 B；30 s 待机实测触发；§5 第 22 项收口，新增第 24—28 项 |
| 2026-12-11 | **v0.9.16 RTT 观测（M12/M13 口径）**：不动报文（`PACKET_SIZE` 仍 16、`PACKET_VERSION` 仍 2、上位机与脚本零改动）。心跳 `endPacket()` 之后记 `g_hbSentUs=micros()`，ack 分支里 `rtt=micros()-g_hbSentUs`，单向延迟 ≈ RTT/2。新增 6 个统计量（last/min/max/sum/n）与 `g_rttLog`；`# hz` 行追加 `rtt_us min/avg/max/n` 并每秒清零；新增串口 `l`（逐包打 `# rtt=x.xxx ms`，不落盘）。**为什么不在报文里加时间戳**：两端时钟无共同原点，50 ppm 晶振 10 min 漂 30 ms = M12 上限量级，单次 offset 校准撑不到 M14 的连续 10 min；往返法不需要时基同步。新增 `tools/rtt_stats.py`（解析明细/汇总，出 P50/P95/σ/峰峰，带 M12·M13 判定与直方图）。编译 **1,023,115 B / 78%、RAM 90,952 B / 27%**。**已上板（12-11，COM14）**：写 1,023,360 B、四段 Hash 通过、NVS 未擦；上板确认 `# hz` 行末出现 `rtt_us min/avg/max/n`，`l` 正确输出 `# rttlog=on（每个 ack 一行）`/`off（仅 hz 行汇总）`，`v` 读回 zero mV 1575/1580/1600/1560/1596（标定未丢）；上位机未连时 `n=0/ack=0`，M12·M13 待 `DWGC_Host.exe` 在线后采 |
| 2026-12-11 | **ch1 → ch11（改一个常量，版本号未升，仍是 v0.9.16）**：`config.h` 的 `WIFI_CHANNEL 1 → 11`，其余零改动；重编 **1,023,115 B / 78%、RAM 90,952 B / 27%**（与改前完全一致）；经 CH343 `COM14` 烧录，四段 Hash 通过、NVS 未擦（`cfgA seq=5`、zero mV 1575/1580/1600/1560/1596 均保留）；原文件备份 `firmware/DWGC_Joystick/config.h.bak_ch1`。**推翻 12-10 的「ch11 无法关联」结论**：那次实际是 softAP 报成功但不发信标（见测试手册 §1.5 第 13 条），被误记为信道问题；今天 ch11 下 AX201 正常关联（`Channel: 11`、RSSI −41、81—108 Mbps），1 m 丢包 **0.11%**、5 m 最优 **0.13%**。现场 scan 支持这次选择：ch1 有 6 个强 AP（全部 ≥81%）、ch6 有 11 个、ch11 只有 2 个。**遗留**：版本号未升，交付前须与报告口径对齐（建议记作 `v0.9.16+ch11` 或升 v0.9.17）；`docs/测试手册.md` §1.4 的「ch1 兼容性最好」一句同步更正 |
| 2026-12-12 | **M12/M13 延迟定稿**：三次有效轮 15:45 / 16:01 / 16:11（均 1 m、ch11、CSV 关、预热 15 s、5 min 静置），8,999 样本取中位 **P50 2.09 / P95 5.49 / max 42.09 / σ 2.28 / 峰峰 41.07 ms**。判定：P50、P95、σ 达标，max 与峰峰未达；>20 ms 共 28 个（0.31%）、>30 ms 11 个（0.12%）。尖刺两形态：单点（16:01 第 164 秒 42.1 ms）与持续 2—4 s 抬升（16:11 第 97—100 秒 33—45 ms，疑遮挡）。作废三轮：13:33 工具故障、15:26 环境受扰、15:55 `q` 误开 CSV |
| 2026-12-12 | **v0.9.17 M2 帧率 94.56 → 100 fps**：发送相位 `tLastSend = now` 改 `+= sendPeriod`（落后超 4 周期重锚），`# hz` 新增 `tx=`。实测 45 个连续 1 s 窗口 `tx` 恒 100（`_t/serial_m2_fps_20261212_1702.log`）。**口径修正**：帧率只认 `tx=`，不再用上位机收包数或 `seq` 增量换算。编译 1,023,195 B / 78% |
| 2026-12-12 | **v0.9.18—v0.9.19 M11 按键 26.1 → 10.11 ms**：先加设备侧打点（采样回调记 `micros()`，`endPacket()` 后结算），首测 64 次 max 26.1 ms；根因 OLED 每 500 ms 整屏刷新 1 KB I2C（≈25 ms）卡主循环，v0.9.19 把 `oledDraw()` 搬到 core 0 任务并加 `k` 命令逐次打印。复测 70 次 平均 6.94 / P50 4.89 / P95 9.64 / **max 10.11 ms**，>20 ms 零次。副产品：无客户端时按键被 10 Hz 保活拖成 max 97.1 ms，`key_test` 加 `tx=100` 前置自检 |
| 2026-12-12 | **v0.9.20—v0.9.23 T3 深休眠打通**：`ACTIVITY_MIN` 16→60、新增 `ACTIVITY_MIN_TRIG` 300、动作改连续 3 拍判据、唤醒打印触发值；`doDeepSleep()` 统一入口 + 睡前 `rtc_gpio_pullup_en()` 把 A/B 上拉切进 RTC 域 + 新增 `o` 命令。实测 18:48:21 自动进睡（900 s）、`o` 后 83 s 无设备枚举、按 A 唤醒且标定不丢。编译 1,024,339 B / 78%。§5 第 11、13、22、24 项收口，新增第 29—31 项；同步更新 `测试手册.md`（T0/T6/T3 重写）、`项目状态.md` |
| 2026-12-12 夜 | **v0.9.24 M14 对照开关（未烧录）**：`config.h` 新增 `WIFI_LEGACY_ONLY`（置 1 时 AP 只跑 11b/11g、关 11n 聚合），抽出 `applyWifiProtocol()` 并在 `setup()` 与 `w` 重试两处调用，横幅打印 `# wifi: legacy_only=1 set_protocol=ok` 作证据；同时把横幅/OLED 版本号从滞后的 v0.9.19 统一补到 v0.9.24。编译 1,024,455 B / 78%、RAM 90,992 B / 27%。新增 `tools/run_m14_3rounds.ps1` + `.bat`（三轮取中位、自动判有效性、落 `_t\m14_3r_*_summary.txt`） |
| 2026-12-13 上午 | **v0.9.25 M15 338 → 212 ms**：`ACK_TIMEOUT_MS 300→200`、`LINK_CHK_MS 100→50`（原组合理论最坏 400 ms）；`WIFI_LEGACY_ONLY` 关回 0 以分离归因。两轮对照实测回中 338 → **212 ms**，回中 1.00/1.20 帧，全程 100 fps、`seq` 缺号 0。**副作用**：连丢 2 心跳即判断线，M14 必须复跑 |
| 2026-12-13 午后 | **v0.9.26 缺陷 D1 根治**：`TRIGGER_DEAD_MV 25→70`（85 mV 尖峰盖不住）、新增静置自动零点跟踪（`AUTOZERO_*`：10 mV/s、±250 mV、不写 NVS、`g` 可关）、漂移基准改标定零点 `g_zeroBase` 与跟踪量 `g_zeroAdjust` 分离。实测 run6 30.01 s / 3002 帧：五路 **100% 归零、σ=0.00、max=0**；M24 两轮 600 心跳零误报、补偿 7—43 mV。死区那轮用 116 mV（运行时落 NVS），`config.h` 仍 75 待拍板 |
| 2026-12-13 晚 | **v0.9.27 M8 阶跃自测 + 编译选项回归 `CDCOnBoot=default`**：新增 `STEP_*` 与串口 `x`，理想阶跃走同一 EMA 路径、200 Hz 逐拍打印（自测期间关 CSV、停极值、冻结跟踪）。两轮实测首拍 **51.00%**、τ 7.03/7.04 ms、**Gd 4.80 ms**、到 90% 11.5 ms、`drop=0`；编译 **1,031,419 B / 78%、RAM 95,088 B / 29%**（`_build_v13c`）。已知小瑕疵：`x` 首拍可能写 1 行负回绕 `el_us`，分析脚本按 `el > 11 s` 过滤 |
| 2026-12-13 第 0 波 | **一次性补齐 9 项指标 + 判据改述**：M15/M17（断线）、M7/M24（静置与漂移）、M4/M5（中位偏差）、M18/M19/M20（心跳/带宽/重绘）、M8（阶跃）、M9（两点标定）、M10（扳机 0.64% FS）、M22（26.30 s）、M27（供电中断）、M29/M30（0.771 W / 40 h 推算）。指标基数 33→31（删 M25/M31），总账 **22 达标 / 5 未达 / 2 部分 / 0 未测 / 2 未启动**，见 `docs/验收规格台账.md` |
| 2026-12-14 白天 | **M14 排查（只动工具与证据，不动主固件）**：11b/g 对照改走网卡侧（AX201 关 11n/ac/ax）——arduino-cli 三次卡在库依赖探测，只出 bootloader，故未用 `WIFI_LEGACY_ONLY=1` 编 `DWGC_Joystick_legacy`。新增 `tools/m14_link_probe.bat`、`m14_ping_probe.bat`、`serial_ping.ps1`、`serial_query.ps1`、`set_11n_mode.ps1`；`_t/` 落 M14 run24—43 共 20 轮。结论：关 11n 无改善（8.36/9.05%），定性同频干扰 + 射频卡死态，定稿「未达」。§5 第 29 项改判 |
| 2026-12-14 晚 | **M33 档案云托管（横幅仍 v0.9.27，未升版）**：`config.h` 加 `ONENET_*` 一组参数（默认 `ONENET_ENABLE=1`、明文 1883、`ONENET_BUF_SIZE 512`）；`.ino` 加 `onenetPublishArchive()` / `onenetOnMessage()` / `onenetBegin()` / `onenetLoop()` 与串口 `E`，导出前补 crc/seq、`g_autoCalThisBoot` 守卫空板首启、兼容下发纯字符串、回执延时 500 ms。新增 `tools/blob_decode.py`、`m33_import_probe.ps1`、`m21_power_cycle_capture.ps1`、`m28_sleep_wake.ps1`。编译 **1,043,733 B / 79%、RAM 96,196 B / 29%**；导出 143 ms、空板恢复 6.9 s。§5 第 31 项改判、新增第 32—37 项 |
| 2026-12-16 下午 | **v0.9.41 限 WiFi 发射功率 11 dBm**：`setup()` 与串口 `w` 两处 `WiFi.setTxPower(WIFI_POWER_11dBm)`（20 dBm 峰值约 350 mA，与手机充电共用 USB 集线器时拉塌 5 V，`softAP=1` 却不发信标）。编译 **1,177,545 B / 89%、RAM 100,140 B / 30%**（`_build_v0941`），已烧板；§1.3 新增行、§4 新增 AP 信道契约、§5 新增第 41—46 项 |
| 2026-12-16 傍晚 | **v0.9.42 AP 信道 ch11 → ch1**：`config.h` `WIFI_CHANNEL 11→1`（ch11 出现同频强 AP `CQUST-T` −42 dBm）、版本串 4 处升 v0.9.42。编译 1,177,545 B / 89%、RAM 100,140 B / 30%（`_build_v0942`）；**19:07 真机 T11 第 5 轮 P95 28 ms（n=197）**，T11 ② 首次通过 |
| 2026-12-16 夜 | **v0.9.43 初编（22:33 未烧）+ T10 体感 `0xAA` 首抓 + M32 冷启动测试**：`.ino` 加陀螺零偏（开机静止 50 次）、`vibeZeroLevel()` 与串口大写 `Y`、`vibePrint` 增 `ofs`；`config.h` 先改 `FW_VERSION v0.9.43`/`FW_VER_NUM 943`（.ino 横幅仍 v0.9.42）；`_t/vibe.csv` 抓到 419 条 `0xAA`（70.2 s，5.97 fps，静态 pitch −8 / roll +14）；App 5 次 force-stop 重启 wall_to_green 1262—1892 ms（`_t/m32_boot_app_20261216/boot_app_results.txt`）。§1.3 增 VIBE 三行、§4 增 0xAA 契约、§5 增第 41—46 项 |
| 2026-12-16 深夜 | **v0.9.43 版本串四处统一并烧板 + T10 体感实测通过**：`.ino` 头注释/两处 OLED/串口横幅与 `config.h` 统一 v0.9.43 后重编 `firmware/_build_v0943/DWGC_Joystick_v0943.bin` 1,178,928 B（Sketch 1,178,673 B / 89%、RAM 100,164 B / 30%，SHA256 `7DE7E313…5A71`），COM15 烧录 `Hash of data verified`。T10 `y` 实测：平放 pitch −1.2 / roll +0.4°；X 箭头朝下立起 5 次 pitch −89.3/−89.3/−89.2/−89.2/−89.3°（误差 0.7~0.8°，通过）；`Y` 水平归零 `ofs=-2.5/+0.8` 后回读 0.1~0.5°/−0.2~0.1°（仅 RAM）；静止陀螺残差 |w|≈0.5~2.4 dps（要求上电静止）；`0xAA` 419 条 / `0xA5` 4243 条 = 10.13:1（6 B、±30° 饱和、6° 死区、ω max 220°/s），绝对 10 帧/s 待固定 WLAN 复抓。证据 `_t/t10_vibe_y_20261216.log`。§5 第 41、44 项收口，43 项改为待复抓；§1.3、§3 同步 |
| 2026-12-17 上午 | **v0.9.44 AP 信道 ch1 → ch11**：用户实测 1 号信道手机扫不到 `DWGC-AP`，`config.h` `WIFI_CHANNEL 1→11`，版本串 4 处升 v0.9.44；复用 `_build_v0943` 增量重编 `DWGC_Joystick_v0944.bin` 1,178,928 B（Sketch 1,178,673 B / 89%、RAM 100,164 B / 30%，SHA256 `1BA1F036…4BBE`），COM15 烧录 `Hash of data verified`，重启回 COM16。串口 `w` 回读 `# ap: softap=1 ch=11 mode=2 txp=44 ps=0 clients=0 ip=192.168.4.1`，确认 11 信道生效、11 dBm 限功率保持。注意 ch11 此前有同频 `CQUST-T` 干扰记录，后续以手机/PC 实际连接稳定性为准 |
| 2026-12-17 晚 | **v0.9.48 + App v0.1.6 收尾 M32**：固件新增 `C` 清空当前槽 / `S` 恢复四套出厂预设，`ONENET_ENABLE=0`、`WIFI_CHANNEL 11`；App v0.1.4 修滑条回弹、v0.1.5/v0.1.6 加 50 ms 独立看门狗（1.2 s）与 `DWGC_STATE` 日志；T11③ 全过（断电到变红 1.169 s、切移动数据恢复、空档案 code=3、断电持久化），M32 判达标，总账 26 达标 / 4 未达 / 1 部分 / 0 未测 / 0 进行中 |
| 2026-12-17 上午 | **T10 体感 0xAA 绝对 10 帧/s 复抓通过**：电脑手动固定连 `DWGC-AP` 后运行 `t10_vibe_recapture.py`，20.0 s 窗口收 **A5 2000 条（99.99 fps，seq 跨度 1999，丢包 0.0%）、AA 199 条（9.95 fps）、A6 199 条（9.95 fps）**；活跃 21/21 秒、每秒 A5 中位 100、AA 中位 10（min 0 / max 11）、AA:A5=0.0995（设计 0.1000），脚本判定通过。证据 `_t/t10_recheck_20261217_104225.summary.txt` / `.csv`。T10 收尾完成 |
