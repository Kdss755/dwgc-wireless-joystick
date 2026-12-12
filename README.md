# DWGC —— 无线体感游戏摇杆系统

ESP32-S3 单主控的体感手柄：六路模拟量 200 Hz 采样，一阶低通 + 圆形死区 + 归一化，经原生 USB HID 作手柄上报，同时以 16 B 报文走 Wi-Fi UDP 发给上位机做波形与质量监测。毕业设计项目，周期 4 周，硬件成本 105 元。

## 1. 系统结构

```
KY-023 ×3（左右摇杆四轴 + 扳机） ┐
微动 ×3（A/B/C）                ├→ ESP32-S3 ─┬→ USB HID 手柄（Windows 免驱）
1kΩ×2 分压（3V3 电量）          ┘   ADC1 六路  ├→ Wi-Fi UDP 4210 → Qt 上位机
                                               └→ OLED 状态页（I2C）
```

- 采样：`esp_timer` 周期回调 200 Hz（5 ms），主循环只做上报、HID、统计。
- 信号处理：一阶低通，时间常数 7 ms（α≈0.510，群延迟≈4.8 ms）；**圆形死区**在 **mV 空间**按 `√(dx²+dy²)` 联合判定，死区外走**两段折线**（内圈细调、外圈快调）；沿推动方向求两侧实际行程，两端精确满偏。
- 输出：TinyUSB 复合设备，CDC 串口与 HID 手柄共存；**双模可切换**（串口 `m`：BOTH / HID / UDP）。UDP 100 帧/s（16 bit 轴），HID 8 bit。
- 链路：UDP 心跳帧 16 B（magic `0xA6`，100 ms）+ 数据帧 16 B（magic `0xA5`）。上位机每收到一个心跳回 2 B ack（`0xA7`），固件 300 ms 收不到即判为断线（连续丢 3 个心跳）、数据帧轴值强制回中，ack/客户端回来即恢复；不回 ack 的老客户端退回「无客户端 + 3 s」兜底。
- 参数：**NVS 持久化**（`Preferences`，命名空间 `dwgc`）。串口 `c` 一键校准（零点 + 已累计的极值）、`r` 清空极值重学、`+`/`-` 调死区、`m` 切输出模式，全部落盘，上电自动加载；`s` 临时关掉待机逻辑（不落盘）。
- 本地提示：OLED 状态页（SSD1306 128×64，I2C GPIO8/9）+ 板载 WS2812 四色灯（绿正常/黄断链/红低电/紫漂移）。
- 电源管理：30 s 无操作进待机（关屏 + 停上报，动一下即恢复），15 min 自动进深度休眠；按 A/B 可唤醒（v0.9.23 起把按键上拉切进 RTC 域，无需外部电阻），另有 10 min RTC 定时器兜底。**深休眠电流未实测**，理论约 0.15 mA 量级（RTC 上拉约 150 µA 计入），不引用芯片手册的 10 µA。

## 2. 引脚

| 功能 | GPIO | ADC 通道 | 备注 |
|---|---|---|---|
| 左摇杆 X | 1 | ADC1_CH0 | |
| 左摇杆 Y | 2 | ADC1_CH1 | |
| 右摇杆 X | 4 | ADC1_CH3 | |
| 右摇杆 Y | 6 | ADC1_CH5 | |
| 扳机 | 7 | ADC1_CH6 | 第三只 KY-023 的 RY |
| 电量 | 5 | ADC1_CH4 | 3V3 经两只 1kΩ 分压（排针 5V 带不动负载，2026-12-04 实测否决） |
| OLED SDA / SCL | 8 / 9 | — | SSD1306 128×64，地址 0x3C，I2C 400 kHz（**不用 16**：那是板载 WS2812 灯的数据脚） |
| 板载 WS2812 RGB | 16 | — | 板载器件，不用接线；`neopixelWrite()` 做本地状态提示 |
| 按键 A / B / C | 18 / 21 / 47 | — | 内部上拉，按下接地 |
| USB D− / D+ | 19 / 20 | — | 原生 USB（OTG 口） |

全部模拟量走 ADC1，避开 GPIO0/3/45/46（启动 strapping 引脚）。

## 3. 目录

```
.
├── firmware/
│   ├── DWGC_Joystick/      主固件：.ino + config.h + pins.h + joystick_core.c/.h
│   ├── I2CScan/            I2C 扫描小工具
│   ├── WifiDiag/           Wi-Fi 复位/关联诊断（RTC 启动计数、事件回调、功率回读，纯 ASCII 日志）
│   ├── WifiCheck/          最小热点固件（只开 AP 打 station 数，12-07 起停用，改用 WifiDiag）
│   └── ModuleCheck/        六路上电自检
├── host/DWGC_Host/         Qt 6 Widgets 上位机（CMake）：UDP 实时波形、丢包、抖动
├── tools/                  收包落盘、抖动统计、串口转 UDP、标定与自检脚本
└── docs/                   接线表、项目状态，以及三份设计文档（已隐去个人身份信息）
    ├── 工程方案与指标量化书.docx       需求分解与 33 项量化指标
    ├── 模块采购清单.docx              BOM 与三档预算
    ├── 项目数据记录与理论对照.docx     实测数据与理论值对照
    └── images/                      接线实物照片（分压电阻插法、面包板走线）
```

`joystick_core.c` 不依赖 Arduino，可在 PC 上单独编译做单元测试——这是算法层能被复核的前提。

## 4. 编译与运行

固件（Arduino 框架，core `esp32:esp32@3.3.10`）：

```
arduino-cli compile --fqbn esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=cdc,FlashSize=8M,PSRAM=enabled firmware/DWGC_Joystick
arduino-cli upload  --fqbn esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=cdc,FlashSize=8M,PSRAM=enabled -p COMx firmware/DWGC_Joystick
```

`USBMode=default` 是 HID 与 CDC 共存的关键；`CDCOnBoot=cdc` 让串口开机可见。

烧写注意：固件跑 TinyUSB 时，直接对复合设备的 CDC 口 upload 会 `Failed to connect`，需改走板载 USB-UART 的 COM 口，或先按住 BOOT 进下载模式。

上位机（Qt 6，CMake + Ninja）：

```
cmake -S host/DWGC_Host -B host/DWGC_Host/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH=<Qt 安装路径>
cmake --build host/DWGC_Host/build
host/DWGC_Host/build/DWGC_Host.exe            # 监听 UDP 4210
host/DWGC_Host/build/DWGC_Host.exe demo.csv   # CSV 回放，无硬件也能看
```

数据落盘与统计：

```
python tools/udp_recv.py udp_log.csv
python tools/latency_stats.py udp_log.csv
python tools/serial_bridge.py --port COMx      # 无 Qt SerialPort 时，串口转 UDP
```

## 5. 报文（16 B，小端，`PACKET_VERSION 2`）

| 偏移 | 字段 | 类型 | 说明 |
|---|---|---|---|
| 0 | magic | u8 | 固定 0xA5，过滤杂包 |
| 1 | id | u8 | 设备号 |
| 2 | seq | u16 | 包序号，算丢包率 |
| 4 | x / y | i16 ×2 | 左摇杆，±2000 |
| 8 | x2 / y2 | i16 ×2 | 右摇杆，±2000 |
| 12 | trig | i16 | 扳机行程 −1000…+1000 |
| 14 | buttons | u8 | bit0=A bit1=B bit2=C |
| 15 | vbat | u8 | 0.1 V 为单位 |

## 6. 实测（2026-12-02 起逐版追加，每行已标注版本）

> v0.7（12-03）把每路 ADC 改为同通道连读 3 次压串扰，单次采齐耗时约 ×3。下表的耗时与抖动属 v0.6，**v0.7 必须重测**，不得直接沿用。

| 项 | 结果 |
|---|---|
| 采样率 | 200 Hz，`dt_us` 均值 5000 |
| 周期抖动 | −474 / +526 µs（未达自定 ±0.2 ms） |
| 单次采齐六路 | 303 µs（v0.6 单读） |
| 单次采齐六路（v0.9.1 上板） | `cost=892 µs`（周期 5000 µs，占 17.8%），12 s 原始日志 `_t/serial_capture.txt` |
| UDP 速率（早期口径，已作废） | 曾按 `seq` 增量算得 100.0 帧/秒，实为 94—95 fps 的误算；**现行口径只看 `# hz` 的 `tx=`**，见下表 12-12 行 |
| 轴极值（LX/LY） | 0–3097 mV（≈3842 码≈11.9 bit） |
| 上电稳定性（v0.9.1） | 20 dBm 满功率 + 电脑 USB 供电连跑 10 min 30 s，`boot#` 恒为 1、零复位；客户端 `STA JOIN` → `DHCP OK 192.168.4.2` → `rssi −37 dBm` |
| 编译占用（v0.9.1，历史） | Flash 1021625 B / 77%；RAM 90764 B / 27%（烧录回执 `Wrote 1021872 bytes`、Hash verified） |
| 满行程扫描（v0.9.2 / v0.9.3，12-08） | 四轴 −2000/+2000、扳机 −1000/+1000 全部打到；4321 行中 645 行轴值非零（约 38 s 手动扫掠），`_t/sweep_full.log` |
| 单次采齐六路（v0.9.2 上板） | `cost=907 µs`（周期 5000 µs，占 18.1%），`drop=0` |
| 采样抖动（12-08 扫描窗） | −778/+778 µs（4222—5778 µs，90 个 1 s 窗）；比 12-07 的 −474/+526 更差，仍未达 ±0.2 ms |
| 校准写入中心（v0.9.2，12-08） | L 1627/1628、R 1644/1605、T 1638 mV；`e` 极值 RX/RY/TRIG 各 0—3135 mV，LX/LY 只采到 span 102/108 mV（退回标称 0/3100） |
| **上报帧率（v0.9.17，12-12）** | 45 个连续 1 s 窗 `tx` 全为 **100、min=max=100**；旧版 94.56 fps 的根因是发送相位重置，不是 CSV |
| **编译占用（v0.9.23，12-12 当前）** | Flash **1,024,339 B / 78%**；RAM 90,960 B / 27% |
| **按键响应（v0.9.19，12-12）** | 70 次：平均 6.94 / P50 4.89 / P95 9.64 / **max 10.11 ms**，>20 ms 零次（目标 ≤20 ms） |
| **1 m 往返延迟（12-12 三次中位）** | P50 **2.09** / P95 **5.49** / max 42.09 / σ 2.28 / 峰峰 41.07 ms；P50、P95、σ 达标，max 与峰峰受偶发尖刺影响未达 |
| **5 m 丢包（12-12 三轮）** | 0.29 / 1.00 / 6.33%，**中位 1.00%**（目标 ≤0.5%，未达；6.33% 来自一次约 60 s 环境黑洞） |
| **深休眠（v0.9.23，12-12）** | 无操作 900 s 自动进睡；`o` 命令触发后 83 s 内无任何 USB 枚举；按 A 唤醒后 NVS 标定不丢（1652/1653/1678/1636/1666 mV） |

## 7. 已知限制

- 抖动 ±0.5 ms 未达自定 ±0.2 ms：Wi-Fi 任务优先级高于 `esp_timer` 回调。
- 串扰治理的改善幅度**仍未重测**：`cost` 从 12-07 的 892 µs 变成 12-08 的 907 µs，只能作侧面参考，不能当「串扰已解决」的证据。极值校准已跑通一轮（`c` + `e`，`_t/serial_cal.txt`），但左摇杆两轴没采到行程。**12-12 更正：OLED 与休眠唤醒都已上板验证通过。**
- HID 采用标准 8 bit 轴描述符（`HID_AXIS_FULL 127`），任务书本身未规定 HID 位宽；16 bit 主数据走 UDP。方案书 M26 已按此重述。
- 扳机实测跨度：12-04 曾只有 527 mV（1348–1875 mV，接线未稳时的读数），**12-10 标定后为正侧 1469 mV、负侧 1646 mV**，与设计值一致；但扳机通路存在**慢漂**（raw 两分钟内可漂 200 mV 以上），固件用 `ACTIVITY_MIN_TRIG 300` 把它挡在待机判据之外，属硬件特性。
- 校准是**零点 + 极值**（极值由采样回调持续累计，`c` 一键写入），不是严格的五点：只校端点与零点，不校中段非线性。电位器若中段非线性大需退回多点标定。
- **电量只能显示"供电在不在"**：分压接 3V3 轨（LDO 恒定），测不出 4.6 V 级跌落，也算不出电池百分比。OLED 因此显示 `PWR x.xxV EXT OK` 而不是数字百分比；要真电量须换 100 kΩ/20 kΩ 分压接电池、把 `VBAT_SRC` 置 1（见 `docs/接线表.md`）。
- **深度休眠唤醒（12-12 已解决）**：S3 深睡关闭数字域内部上拉，纯 `INPUT_PULLUP` 的按键会悬空变低、EXT1 立刻误判成按下（实测「睡 1 秒就醒」）。v0.9.23 睡前用 `rtc_gpio_pullup_en()` 把 A(18)/B(21) 上拉切进 RTC 域，实测 `o` 后 83 s 无枚举、按 A 正常唤醒。C 键 GPIO47 不在 RTC 域，只能 A/B 唤醒；另有 10 min RTC 定时器兜底。
- **「热点能搜到却连不上」多数在客户端侧（2026-12-07 定位）**：测试固件 SSID 从 `ESP32-S3_Hotspot` 改成 `DWGC-AP` 后，电脑/手机仍用旧配置去连，Windows 不报密码错、只报「无法连接到此网络」；手机连到无外网出口的独立 AP 会判「无 Internet」并在几秒后自动切回移动数据，表现为「连上就掉」。排查用 `firmware/WifiDiag/`（ASCII 日志 + RTC 启动计数 + `STA JOIN`/`DROP reason` 码），不要再用 `WifiCheck`。
- **串口 CSV 是调试值，不等于对外值**：v0.9.2 起 CSV 打滤波原始值 `s.x..s.trig`，不经过断线回中；`rx..rt` 才是 UDP/HID 的对外值。12-08 11:00—11:22 那批旧口径 CSV（`_t/serial_lj2.txt`、`_t/serial_rj4.txt`）五轴恒 0，不能当「摇杆没接」的证据，也不能引用其轴值。
- **左摇杆的极值标定还没采到行程**：12-08 的 `e` 只采到 `# ext LX: span 102 mV`、`LY: 108 mV`（阈值 200 mV），退回标称 0/3100；同一天的扫描里左摇杆能到 ±2000，说明行程存在、是标定步骤没抓住，需重做。
- 截至 2026-12-12：左右摇杆、扳机、电量分压、三只按键、**OLED（GPIO8/9）与 WS2812 均已上板确认并正常工作**；六路模拟 + I2C + 三键 + 原生 USB 全链路可用。
- 云端（OneNET）仅作配置档案与升级包托管，实时链路仍走局域网 UDP。

## 8. 说明

仓库内容为课程设计/毕业设计过程产物，文档中的量化指标多为自定指标（任务书依据一栏已逐条标注），非行业标准。仅供学习交流。
