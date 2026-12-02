// ============================================================
// 无线体感游戏摇杆系统 —— 参数与协议定义
// ============================================================
#ifndef CONFIG_H
#define CONFIG_H

// —— 采样与上报 ——
// 方案书 M1 要求 200 Hz（5 ms±0.2 ms），M2 要求 100 帧/s。
// 采样由 esp_timer 周期回调驱动（5 ms 定时），不再依赖 loop() 的轮询精度；
// 实测抖动与单次采样耗时由固件每秒打印一次，报告里直接引用这两个数，不靠估算。
#define SAMPLE_HZ 200     // 采样率（v0.6 起 200 Hz，Ts = 5 ms）
#define TELEMETRY_HZ 100  // UDP 上报率（每 2 个采样帧发 1 包）

// —— 摇杆 / 扳机 ——
#define ADC_MAX_MV 3300   // 3.3V 参考
#define JOY_CENTER_MV 1650 // 中位理论值，实测后按需修正（固件 c 键可重标）；左右摇杆共用
#define DEADZONE_MV 120   // 中位死区 ±120 mV（约 3.6% 满量程）
// 扳机改为第三只 KY-023 摇杆的 RY 轴（左右摇杆占掉四轴后，单独一只作扳机），双向、以中位为 0：
//   前推 → 0…+1000，回拉 → 0…−1000，两侧各自按实测跨度归一化。
// 中心值取 1650 mV（3V3 供电时的理论中位）；两侧跨度先各填 1450 mV（约 3100 mV 满偏）；
// 上板实测后必须用实测值替换这三组数，口径见 docs/接线表.md「扳机标定」。
#define TRIGGER_CENTER_MV   1650
#define TRIGGER_SPAN_MV     1450  // 前推侧跨度（中心 → 前推满偏）
#define TRIGGER_SPAN_NEG_MV 1450  // 回拉侧跨度（中心 → 回拉满偏），两侧不对称时分别填
#define TRIGGER_DEAD_MV     120   // 扳机中位防误触死区，与摇杆同值
#define TRIGGER_FULL        1000  // 每侧满偏输出幅值（前推 +1000，回拉 −1000）
#define TRIGGER_INVERT      0     // 0 = 前推电压升高；若实测相反改为 1，不必改接线
// —— 一阶低通：用时间常数定义，不再手填 alpha ——
// 口径说明（这处以前是文档与代码不一致的根源，v0.6 起统一为"由 tau 反算 alpha"）：
//   连续域时间常数 tau 与离散域群延迟 Gd 是两个数，报告里必须写清用的是哪个。
//   tau = 7.0 ms，200 Hz 下 alpha = 1 - exp(-5/7) ≈ 0.510，群延迟 Gd ≈ 4.8 ms。
//   选 7 ms 的理由：方案书 M8 要求群延迟 ≤ 7 ms（必达），M7 的 0.5 LSB 噪声目标
//   与之直接对立，因此按 M8 定 tau，M7 降为记录项并在报告里给噪声分析。
#define FILTER_TAU_MS 7.0f

// —— USB HID 手柄（S3 原生 USB，TinyUSB 复合设备：CDC 串口 + HID 手柄同时存在）——
// 编译时必须选 USBMode=default（USB-OTG / TinyUSB），硬件 CDC+JTAG 模式下 HID 不可用。
// 好处：同一根 OTG 线上既有 CDC 串口（可打 CSV）又有手柄，不需要为调试让路。
#define HID_ENABLE      1
#define HID_AXIS_FULL   127   // 内置描述符是 int8 轴（8 位），轴值须显式降位
#define HID_HEARTBEAT_MS 100  // 值不变时每 100 ms 补发一帧，避免主机判定无信号

// —— OLED（0.96" SSD1306，I2C）——
// 实物背面有 IIC 地址选择：0x78 → 7 位地址 0x3C（默认），0x7A → 0x3D
#define OLED_I2C_ADDR 0x3C

// —— 电源检测（分压 1:1，读数 ×2 得电池电压）——
#define VBAT_DIVIDER 2.0f
#define VBAT_LOW_MV 4600  // 5V 供电低于此值判为掉电预警

// —— 网络 ——
#define WIFI_SSID "DWGC-AP"
#define WIFI_PASS "dwgc1234"
#define UDP_PORT 4210
#define HOST_IP "192.168.4.2"   // 上位机固定 IP（AP 模式）
#define DEVICE_ID 0x01

// —— 报文格式（小端，定长 16 B）——
// magic(1) id(1) seq(2) x(2) y(2) x2(2) y2(2) trig(2) buttons(1) vbat(1)
// x/y = 左摇杆，x2/y2 = 右摇杆，均为去中位后的 mV 偏移（±2000）；trig 为中位 0 的 ±1000
#define PACKET_SIZE 16
#define PACKET_MAGIC 0xA5
#define PACKET_VERSION 2

#endif // CONFIG_H
