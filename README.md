# DWGC —— 无线体感游戏摇杆系统

ESP32-S3 单主控的体感手柄：六路模拟量 200 Hz 采样，一阶低通 + 圆形死区 + 归一化，经原生 USB HID 作手柄上报，同时以 16 B 报文走 Wi-Fi UDP 发给上位机做波形与质量监测。毕业设计项目，周期 4 周，硬件成本 105 元。

## 1. 系统结构

```
KY-023 ×3（左右摇杆四轴 + 扳机） ┐
微动 ×3（A/B/C）                ├→ ESP32-S3 ─┬→ USB HID 手柄（Windows 免驱）
1kΩ×2 分压（5V 电量）           ┘   ADC1 六路  ├→ Wi-Fi UDP 4210 → Qt 上位机
                                               └→ OLED 状态页（I2C）
```

- 采样：`esp_timer` 周期回调 200 Hz（5 ms），主循环只做上报、HID、统计。
- 信号处理：一阶低通，时间常数 7 ms（α≈0.510，群延迟≈4.8 ms）；圆形死区按 `x²+y²` 与半径比较；每轴独立零点与跨度归一化到 ±2000。
- 输出：TinyUSB 复合设备，CDC 串口与 HID 手柄共存；UDP 100 帧/秒。
- 参数：中位、跨度、死区、模式存 NVS（Preferences），掉电不丢。

## 2. 引脚

| 功能 | GPIO | ADC 通道 | 备注 |
|---|---|---|---|
| 左摇杆 X | 1 | ADC1_CH0 | |
| 左摇杆 Y | 2 | ADC1_CH1 | |
| 右摇杆 X | 4 | ADC1_CH3 | |
| 右摇杆 Y | 6 | ADC1_CH5 | |
| 扳机 | 7 | ADC1_CH6 | 第三只 KY-023 的 RY |
| 电量 | 5 | ADC1_CH4 | 5V 经两只 1kΩ 分压 |
| OLED SDA / SCL | 16 / 17 | — | SSD1306，地址 0x3C |
| 按键 A / B / C | 18 / 21 / 47 | — | 内部上拉，按下接地 |
| USB D− / D+ | 19 / 20 | — | 原生 USB（OTG 口） |

全部模拟量走 ADC1，避开 GPIO0/3/45/46（启动 strapping 引脚）。

## 3. 目录

```
.
├── firmware/
│   ├── DWGC_Joystick/      主固件：.ino + config.h + pins.h + joystick_core.c/.h
│   ├── I2CScan/            I2C 扫描小工具
│   └── ModuleCheck/        六路上电自检
├── host/DWGC_Host/         Qt 6 Widgets 上位机（CMake）：UDP 实时波形、丢包、抖动
├── tools/                  收包落盘、抖动统计、串口转 UDP、标定与自检脚本
└── docs/                   接线表、项目状态，以及四份设计文档（已隐去个人身份信息）
    ├── 工程方案与指标量化书.docx       需求分解与 33 项量化指标
    ├── 模块采购清单.docx              BOM 与三档预算
    ├── 项目数据记录与理论对照.docx     实测数据与理论值对照
    └── 项目问题与解决记录.docx        22 项问题、根因与防复发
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

## 6. 实测（2026-12-02，固件 v0.6，YD-ESP32-S3 / N8R2）

> v0.7（12-03）把每路 ADC 改为同通道连读 3 次压串扰，单次采齐耗时约 ×3。下表的耗时与抖动属 v0.6，**v0.7 必须重测**，不得直接沿用。

| 项 | 结果 |
|---|---|
| 采样率 | 200 Hz，`dt_us` 均值 5000 |
| 周期抖动 | −474 / +526 µs（未达自定 ±0.2 ms） |
| 单次采齐六路 | 303 µs（v0.6 单读） |
| UDP 速率 | 100.0 帧/秒（按 seq 增量核） |
| 轴极值（LX/LY） | 0–3097 mV（≈3842 码≈11.9 bit） |
| 编译占用（v0.7 当前） | Flash 961507 B / 73%；RAM 89032 B / 27% |

## 7. 已知限制

- 抖动 ±0.5 ms 未达自定 ±0.2 ms：Wi-Fi 任务优先级高于 `esp_timer` 回调。
- v0.7 的串扰治理（连读 3 次）尚未上板验证：串扰改善幅度、单次采齐 6 路的新耗时都还是空白；5 ms 周期余量需以实测 `cost=` 为准。
- HID 采用标准 8 bit 轴描述符（`HID_AXIS_FULL 127`），非 16 bit。
- 扳机实测跨度仅 527 mV（1348–1875 mV），偏小，备选换轴复采。
- 截至 2026-12-04：左摇杆与扳机已接入并实测；右摇杆、电量分压、OLED、三只按键待接线验证。
- UDP 心跳（M18）与断线重连（M15–M17）未实现，固件里只有 HID 心跳。
- 云端仅作配置档案与导出，实时链路仍走局域网 UDP。

## 8. 说明

仓库内容为课程设计/毕业设计过程产物，文档中的量化指标多为自定指标（任务书依据一栏已逐条标注），非行业标准。仅供学习交流。
