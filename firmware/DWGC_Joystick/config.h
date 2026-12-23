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
#define ADC_MAX_MV 3300   // ADC 理论参考电压（仅作记录，不参与轴归一化）
// 11 dB 衰减下 analogReadMilliVolts 实际到约 3100 mV 就饱和（实测满值 3097）。
// 轴归一化若按 3300 算，正向永远只能到 87.7% 且上下不对称 —— 必须按实际可读上限。
#define ADC_SAT_MV 3100   // ADC 实际可读上限（轴归一化与扳机跨度都用它）
#define ADC_MIN_MV 0      // ADC 实际可读下限
#define JOY_CENTER_MV 1650      // 中位理论值，实测后按需修正（固件 c 键可重标）；左右摇杆共用
#define JOY_CENTER_REF_MV 1650  // 标称中位，仅用于把死区 mV 换算成归一化半径
// M6（任务书原文）：死区半径 2%—10% 可调、默认 5%。按正向跨度 ADC_SAT_MV−JOY_CENTER_REF_MV
// ＝1450 mV 算：5% ≈ 73 mV、2% ≈ 29 mV、10% ≈ 145 mV。
#define DEADZONE_MV 75    // **圆形**死区半径（两轴联合判定；75/1450 ≈ 5.2%，对齐 M6 的默认 5%）
// v0.9.56（P0-4）：死区可调范围的唯一出处。串口 +/-、UDP 0xA8 field=1、NVS/云端档案回灌、
// 上位机调参页与手机端滑条全部对齐这一对值。此前串口钳 3%—8%（44—116 mV，比任务书还窄），
// 而 0xA8 却接受 10—400 mV（400 mV 已是正向行程的 27%），同一参数两条写入路径校验不一致。
#define DEADZONE_MIN_MV 29   // = 2% × 1450 mV（DEADZONE_MV 的 5.2% 与四个出厂预设 60/73/105/75 都在区间内）
#define DEADZONE_MAX_MV 145  // = 10% × 1450 mV

// —— 分段线性映射（任务书 3(3)：经分段线性映射输出归一化坐标）——
// 内圈斜率 = CURVE_LOW_GAIN / CURVE_KNEE_NORM = 0.15/0.30 = 0.50（细调）
// 外圈斜率 = (1-0.15)/(1-0.30) = 1.21（快调）；两端锚在 0 与 1，满偏不损失行程。
#define CURVE_KNEE_NORM 0.30f
#define CURVE_LOW_GAIN  0.15f
// 扳机改为第三只 KY-023 摇杆的 RY 轴（左右摇杆占掉四轴后，单独一只作扳机），双向、以中位为 0：
//   前推 → 0…+1000，回拉 → 0…−1000，两侧各自按实测跨度归一化。
// 中心值取实测中位；两侧跨度按 2026-12-10 第三轮完整标定（TRIG 20..3135 mV、中心 1666 mV）
// 写入实测默认：前推 3135-1666 = 1469 mV，回拉 1666-20 = 1646 mV；各档案运行时仍以 NVS 标定值为准。
// 上板实测后仍可用 `c`/`e` 或 App 一键校准覆盖这三组数，口径见 docs/接线表.md「扳机标定」。
#define TRIGGER_CENTER_MV   1666
#define TRIGGER_SPAN_MV     1469  // 前推侧跨度（中心 → 前推满偏，2026-12-10 实测）
#define TRIGGER_SPAN_NEG_MV 1646  // 回拉侧跨度（中心 → 回拉满偏，2026-12-10 实测）
// v0.9.40（2026-12-16）：扳机跨度的合理窗口。真机满行程实测两侧 ≈1469/1646 mV，
//   标称 1469 的 0.9 倍（约 1322）作下限：自动极值学习只采纳 >= 这个数的实测跨度，
//   读档时小于它（或大于 2 倍标称）的跨度视为坏标定、回退标称值。
//   原因：applyExtremes 原门槛是「上电以来总摆幅 ≥200 mV、单侧 >50 mV」，
//   误按一次 c（扳机只被轻推过、或自己漂了几十 mV）就把跨度学成几十到几百 mV，
//   之后轻推一点就满偏 ±1000；且该值被 saveParams 落盘、写进每一套档案，四套全中。
#define TRIG_SPAN_MIN_MV    (TRIGGER_SPAN_MV * 0.9f)
#define TRIG_SPAN_MAX_MV    (TRIGGER_SPAN_MV * 2.0f)
// v0.9.26（2026-12-13）：25 → 70。依据：静置 30 s 抓包（`_t/w0_m7_run4.csv`）里扳机
//   仍有 1.13% 帧漏出单发尖峰，实测最大 −43 码 ≈ 85 mV（换算回输入电压），25 mV 盖不住。
//   70 mV 覆盖 85 mV 尖峰并留 15 mV 余量；代价是低端行程损失 70/1426 ≈ 4.9%，可接受。
#define TRIGGER_DEAD_MV     70     // 扳机中位死区。不能沿用摇杆的 120：实测扳机跨度只有
                                   // 527 mV，120 相当于 23% 行程，扣完几乎没法用。
#define TRIGGER_CURVE       0      // 0 = 线性（M10 线性度 ≤3% 是必达项）；1 = 与摇杆同用两段折线
#define TRIGGER_FULL        1000  // 每侧满偏输出幅值（前推 +1000，回拉 −1000）
#define TRIGGER_INVERT      0     // 0 = 推下时电压升高、T 为正；实测相反再改 1，不必改接线
                                  // 2026-12-10 实测结论：本机扳机推下电压是升高的，
                                  // 置 1 反而让推下变负（串口 t 实测确认），故定为 0。
                                  // 现场若换过接线，串口发一个 t 就能试出正确方向，不必重烧。
// —— 摇杆四轴输出符号（v0.9.10）——
// 位定义：bit0=左X bit1=左Y bit2=右X bit3=右Y；某位置 1 则该轴输出取反。
// 2026-12-10 实测：两只摇杆的 X 都是"往右推 → 负值"，与 HID/游戏约定相反，
// 故翻 bit0|bit2 = 0x05，只对 X 取反，Y 方向保持不变。
// 只翻符号，不动中位与跨度，改完不需要重做 c 标定。
#define JS_AXIS_INV_MASK    0x05
// —— 3 点滑动平均 + 一阶低通组合滤波（v0.9.49，对齐任务书 1(3)）——
//   3 点滑动平均群延迟 = (N-1)/2 * Ts = 1 * 5 ms = 5.0 ms；
//   后接一阶低通，tau = 3.3 ms → alpha = 1 - exp(-5/3.3) ≈ 0.780，Gd_EMA ≈ 1.41 ms；
//   组合群延迟 ≈ 6.41 ms，仍满足 M8 量化目标 ≤7 ms（任务书底线 ≤15 ms）。
// 阶跃 90% 到达时间约 3 拍 ≈ 15 ms；噪声在进入 EMA 前先被 3 点均值压一次。
// v0.9.56（P1-7）：删除 FILTER_MA_WIN 宏——它只被串口横幅打印用过，改它不会改滤波行为
//   （joystick_core.c 里窗口长度固定写死 3 点），保留会让人以为窗口可调。窗口固定 3 点，
//   群延迟 5 ms；要改窗口必须同时改 joystick_core.c 的 ma[6][3]、%3u 与 1/3.0f，并重算 Gd。
#define FILTER_TAU_MS 3.3f

// —— M8 阶跃自测（v0.9.27）——
// 11-30 预研是在 STM32F407 / 100 Hz 上做的（τ=23.2 ms、Gd≈18.6 ms）。
// 现在是 S3 / 200 Hz / 3 点滑动平均 + 一阶低通（α≈0.780、Gd≈6.41 ms），折算值能算出来，但任务书 M8 是"必达"，
// 只有真注入一次阶跃才算实测。串口发 'x' 触发：向 LX 通道注入理想阶跃，
// 走完 3 点均值 + EMA → 归一化同一条路径，200 Hz 逐拍打印，10 s 自动结束。
#define STEP_LO_MV     1650.0f   // 阶跃低电平（= 标称中位）
#define STEP_HI_MV     2650.0f   // 阶跃高电平（+1000 mV，与预研同幅度）
#define STEP_UP_MS     2000      // 2 s 处上跳
#define STEP_DOWN_MS   6000      // 6 s 处回落
#define STEP_TOTAL_MS  10000     // 10 s 结束

// —— USB HID 手柄（S3 原生 USB，TinyUSB 复合设备：CDC 串口 + HID 手柄同时存在）——
// 编译时必须选 USBMode=default（USB-OTG / TinyUSB），硬件 CDC+JTAG 模式下 HID 不可用。
// 好处：同一根 OTG 线上既有 CDC 串口（可打 CSV）又有手柄，不需要为调试让路。
#define HID_ENABLE      1
#define HID_AXIS_FULL   127   // 内置描述符是 int8 轴（8 位），轴值须显式降位
#define HID_HEARTBEAT_MS 100  // 值不变时每 100 ms 补发一帧，避免主机判定无信号
// v0.9.57：HID 报告独立节拍（µs）。改前 HID 写在 UDP 发送判据内，无客户端时被 10 Hz 保活周期
//   拖到最长 100 ms；解耦后 HID 自带 5 ms（200 Hz）相位累加定时，与 TELEMETRY_HZ / 发送周期无关。
#define HID_PERIOD_US    5000
// v0.9.58：HID 扳机轴零点附近死区（单位：HID 8 位轴计数，127 ≈ 1000 mV）。
//   V-6 待机段实测 rx(扳机) 在 −9..+11 计数之间抖动（−1/0 最多），changed 不看死区
//   导致 100 ms 心跳被反复打成 32.6 条/s。|nt| < 该值时归 0；只作用于 HID 上报，
//   不改采样/滤波/UDP 报文。12 计数 ≈ 94 mV，约为扳机满量程的 9%。
#define HID_TRIG_DEADBAND 12
// v0.9.58：HID 摇杆轴小信号归零（8 位轴计数）。待机实测 x/y 残留 ±2—3 计数抖动，
//   会不断触发 changed，把 100 ms 心跳打成 20—60 条/s；|axis| < 8 计数（约 3% 满量程；实测第二摇杆待机 ±4 计数）归 0，
//   只作用于 HID 上报，不改采样/滤波/UDP。
#define HID_AXIS_DEADBAND 8
// v0.9.58：连续流判定阈值（8 位轴计数）。任一轴 ≥ 10 计数或扳机/按键非 0 时视为"使用中"，
//   每 5 ms 节拍都发送报告（真正 200 Hz）；松开回到阈值以下后恢复 100 ms 心跳（10 Hz）。
#define HID_STREAM_TH    10

// —— OLED（0.96" SSD1306，I2C）——
// 实物背面有 IIC 地址选择：0x78 → 7 位地址 0x3C（默认），0x7A → 0x3D
#define OLED_I2C_ADDR 0x3C
#define OLED_ENABLE     1        // 0 = 不编译显示代码（没接屏时省 Flash 与 RAM）
#define OLED_I2C_HZ     400000L  // 1 KB 帧缓冲 @400 kHz 约 25 ms，500 ms 刷一次留足余量
#define OLED_REFRESH_MS 500      // 全屏刷新周期；采样在 esp_timer 任务里跑，不受阻塞影响

// —— 电源检测（3V3 经 1 kΩ×2 分压 1:1，读数 ×2 得 3V3 轨电压）——
// 2026-12-04：分压上端由 5V 改接 3V3 —— 排针 5V 经防反灌二极管，带不动 2 kΩ 负载。
// 分压比没变（仍 1:1），所以还原倍数仍是 ×2，只改低电阈值。
// 代价：3V3 在 5V > 3.6 V 时恒定，测不出 M27 的 4.6 V 细粒度低压预警，只能测"供电中断"。
#define VBAT_DIVIDER 2.0f
#define VBAT_LOW_MV 2900  // 3V3 轨低于 2.9 V 判供电异常（原 4600 是按 5V 轨写的）

// —— 电量显示（任务书 1(6)：显示电量）——
// 这一处必须说清口径，否则"显示电量"就是假话：
//   VBAT_SRC 0 = 分压接 3V3 轨（当前接法）。LDO 输出恒定，读数只能回答"供电在不在"，
//               换算不出电池剩余容量；OLED 显示供电电压与 EXT/LOW 状态，不显示百分比。
//   VBAT_SRC 1 = 分压改接电池正极（须换 100 kΩ/20 kΩ 高阻分压，见 docs/接线表.md）。
//               这时才按 3.3 V(0%)—4.2 V(100%) 算百分比。
#define VBAT_SRC        0
#define BAT_EMPTY_MV    3300   // 单节锂电截止电压（仅 VBAT_SRC=1 时有意义）
#define BAT_FULL_MV     4200   // 单节锂电满电

// —— 无操作休眠与自动关机（任务书 1(6)）——
// "无操作"的判据：四轴都在死区内、三个按键都没按、无 HID 与 UDP 需求。
// 两段策略：先待机（关屏 + 降采样，一动手就醒），再关机（深度休眠）。
// 30 s 这条线对齐方案书 M28「无操作 30 s 进入休眠」——写 120 s 时它就是个不可达标的指标，
// 而这条指标本身是任务书 1(6) 原文要求的，所以改实现不改指标。
#define IDLE_SLEEP_MS     30000UL     // 30 s 无操作 → 待机：关屏、停数据流
#define IDLE_POWEROFF_MS  900000UL    // 15 min 无操作 → 自动关机：深度休眠，约 10 µA
// 活动判据的最小幅值（v0.9.14；12-12 由 16 提到 60）。
// 取 60 计数 = 摇杆满量程（2000）的 3%、扳机（1000）的 6%。真推杆是几百到两千，不会误伤。
// 为什么不能直接判"非 0"：死区只能压住静止噪声，压不住中位漂移。
// 为什么 16 不够（12-12 实测）：零点漂 25 个码值（≈1.25% 满量程，对应 60 mV 漂移阈值内）后，
//   静止残差就稳定在 −25…+30，超过 16，采样回调每 5 ms 刷新一次无操作计时 ——
//   30 s 待机与 15 min 自动关机**全部静默失效**，板子一直按 10 Hz 空耗。
//   实测日志 `_t/serial_t3_idle_20261212.log`：18 分钟零 `# idle` 事件。
// 顺带：drift 告警时不仅提示重新标定，也意味着待机可能失效，见 loop() 的漂移分支。
#define ACTIVITY_MIN      60
// 扳机单独一个门槛（12-12 实测才加）：扳机这一路的模拟量本身在缓慢游走，
//   实测 raw 在两分钟内从 1656 → 1831 → 1886 mV（±100 mV 量级），映射值稳定在 82—137 之间晃。
//   摇杆四路有 75 mV 死区挡着看不出来，扳机没有等效死区，于是它的残差单独就超过 60，
//   使待机/自动关机静默失效。取 200 计数（扳机满量程 ±1000 的 20%）：
//   残差 137 留 1.5 倍余量，而真实扣扳机半程就是 500，不会误判。
//   ⚠ 这是扳机通路的硬件问题（导线/滑臂接触），已记入项目状态；若残差涨到 200 以上，
//   待机会再次失效，届时按 z 重取中位或检查扳机接线。
#define ACTIVITY_MIN_TRIG 300
// 深度休眠唤醒：①EXT1 三按键任意拉低（注意 S3 深睡时内部上拉关闭，模块若无外部
// 10 kΩ 上拉这一路会失效）；②RTC 定时器兜底，到点自动醒一次 —— 保证设备不会变砖。
#define POWEROFF_ENABLE        1
#define POWEROFF_WAKE_PERIOD_S 600    // 兜底唤醒周期（s）；醒来即复位重启，走的还是本份代码

// —— 参数持久化（任务书 1(7)：校准参数与运行配置断电保存，上电自动加载）——
// 用 NVS 的 Preferences。命名空间与键名都要短：NVS 键名上限 15 字符。
// 版本号用于识别旧格式：改字段集合必须同时 +1，否则会读到错位的旧数据。
#define NVS_NAMESPACE   "dwgc"
#define PARAM_VERSION   1

// —— 网络 ——
#define WIFI_SSID "DWGC-AP"
#define WIFI_PASS "dwgc1234"
#define WIFI_CHANNEL 11        // v0.9.47：12-17 实测 ch13 手机和电脑都扫不到 DWGC-AP（设备不认 13 信道），回退 ch11；稳定根因已确认是 ONENET STA，不再依赖换信道
#define WIFI_MAX_CONN 2        // AP 最多允许 2 个客户端
// —— 仅 11b/g、关闭 11n（v0.9.24，M14 攻坚用）——
// 置 1 时在 softAP 之后调 esp_wifi_set_protocol(WIFI_IF_AP, 11B|11G)，AP 只跑
// 传统速率，**不开 HT/11n**，也就没有 A-MPDU 聚合与块确认——12-12 的 5 m 长尾
// （max 42 ms、偶发 60 s 黑洞）怀疑与聚合重传有关，用它做对照实验。
// 代价：速率降到 11g 54 Mbps 上限（100 fps × 16 B ≈ 128 kbps，绰绰有余）；
// 个别只认 11n 的网卡可能连不上或降到 11g 重连。
// 测试完把 0 改回去再编译，交付固件不保留这个开关。
// 2026-12-13（v0.9.25）：为 M15 单独验证，本版先关掉，下一版再单独开做 M14 对照。
#define WIFI_LEGACY_ONLY 0
#define UDP_PORT 4210
#define HOST_IP "192.168.4.2"   // 上位机固定 IP（AP 模式）
#define DEVICE_ID 0x01

// ---------------- OneNET MQTT：M33 档案云端托管（v0.9.28） ----------------
// 判据 M33：档案导出导入 ≤5 s、换机恢复 ≤30 s。
// 口径：明文 1883（Flash 只剩约 280 KB，mbedtls 顶不下 1.25 MB 上限），报告写明"未启用 TLS"。
// 开关：默认 0 = 验收固件不带 MQTT，保持 M2/M14 的干净口径；
//       做 M33 时用 -DONENET_ENABLE=1 单独编一份（AP 会跟着 STA 热点换信道，别混用）。
#ifndef ONENET_ENABLE
#define ONENET_ENABLE 0   // v0.9.46：默认关闭 OneNET MQTT，恢复“纯 AP”验收固件口径。
                          // 2026-12-17 深夜已单独编过一版 ONENET_ENABLE=1 的 v0.9.49 并烧板：
                          // firmware/_build_v0946/DWGC_Joystick_v0949_onenet.bin（SHA256 C5C33E23…A8EA4），源码默认仍为 0。
                          // 2026-12-17 实测发现：ONENET_ENABLE=1 时 onenetBegin() 会把 AP 升为 APSTA
                          // 并让 STA 持续扫描/重连手机热点 dwgc；STA 扫描期间 SoftAP 信标被拖停，
                          // 表现为手机、电脑都很难扫到 DWGC-AP、连上很快断，且 w 重开热点后只稳 10 分钟。
                          // 做 M33 云端托管时单独用 -DONENET_ENABLE=1 编一份，不要与固定信道 AP 混用。
#endif

// STA：板子必须能上公网才连得到 OneNET。手机热点名/密码与 OneNET 三元组
// 统一放在本地 `onenet_secrets.h`（已加入 .gitignore，不随仓库公开）；
// 新环境复制 `onenet_secrets.example.h` 为 `onenet_secrets.h` 后填入真实值。
#if __has_include("onenet_secrets.h")
#include "onenet_secrets.h"
#elif ONENET_ENABLE
#error "onenet_secrets.h missing: copy onenet_secrets.example.h to onenet_secrets.h and fill in local credentials"
#else
#define ONENET_STA_SSID ""
#define ONENET_STA_PASS ""
#define ONENET_PID      ""
#define ONENET_DEVID    ""
#define ONENET_PASS     ""
#endif

#define ONENET_HOST  "mqtts.heclouds.com"
#define ONENET_PORT  1883
#define ONENET_USER  ONENET_PID

#define ONENET_T_POST     "$sys/" ONENET_PID "/" ONENET_DEVID "/thing/property/post"
#define ONENET_T_SET      "$sys/" ONENET_PID "/" ONENET_DEVID "/thing/property/set"
#define ONENET_T_SETREPLY "$sys/" ONENET_PID "/" ONENET_DEVID "/thing/property/set_reply"
#define ONENET_T_POSTREPLY "$sys/" ONENET_PID "/" ONENET_DEVID "/thing/property/post/reply"

#define ONENET_POLL_MS  200    // 主循环多久跑一次 mqtt.loop()
#define ONENET_RETRY_MS 5000   // 连不上时的重试间隔
#define ONENET_BUF_SIZE 1400    // v0.9.32：一条消息要装 fw_ver + 最多 4×184 hex（约 900 B）
#define FW_VERSION      "v0.9.58"   // 上报到物模型 fw_ver，同时用于 OTA 比对；横幅/OLED 也统一引用它
#define FW_VER_NUM      958         // 手机端 0xA9 参数应答里的版本号：9*100+58

// —— 报文格式（小端，定长 16 B）——
// magic(1) id(1) seq(2) x(2) y(2) x2(2) y2(2) trig(2) buttons(1) vbat(1)
// x/y = 左摇杆，x2/y2 = 右摇杆，均为去中位后的 mV 偏移（±2000）；trig 为中位 0 的 ±1000
#define PACKET_SIZE 16
#define PACKET_MAGIC 0xA5
#define PACKET_VERSION 2

// —— 心跳帧（任务书 1(4)：心跳维持；方案书 M18：100 ms ±10 ms）——
// 与数据帧同端口，用不同 magic 分流，避免上位机把心跳当数据画进波形。
#define HB_MAGIC      0xA6
#define HB_PERIOD_MS  100
#define HB_SIZE       16

// —— 链路与漂移（任务书 1(4)(5)）——
// 断线判定有两种判据，固件自动选：
//   ① 上位机按规范每 100 ms 回一个 ack 包（magic 0xA7）：200 ms（= 连续丢 2 个心跳）
//      收不到就判为断线，对应方案书 M15 的「≤300 ms」（含 50 ms 轮询，最坏 250 ms）。
//      为什么不用 softAPgetStationNum() 做这个：AP 客户端射频断开时，station 表要等
//      AP 的 inactivity 超时才更新（默认可达数分钟），根本判不出 300 ms 级的断线。
//   ② 从没收到过 ack（例如只跑 tools/udp_recv.py 收包）：退回「无客户端 + 3 s」判据。
//      这条兜底保证老上位机不会因为不发 ack 就被判成断线、轴值全变 0。
#define ACK_MAGIC           0xA7
#define PARAM_REQ_MAGIC     0xA8    // 手机端参数请求
#define PARAM_RSP_MAGIC     0xA9    // 设备参数应答
#define CFG_XFER_REQ_MAGIC  0xAB    // v0.9.50：手机端整包读取/恢复单套档案（ParamBlob）
#define CFG_XFER_RSP_MAGIC  0xAC    // v0.9.50：固件回传/写入确认
#define KEYMAP_REQ_MAGIC    0xAD    // v0.9.54：上位机下发/读回按键映射与宏（任务书 2(2)）
#define KEYMAP_RSP_MAGIC    0xAE    // v0.9.54：固件应答 status + 当前 KeyMapBlob
#define KEYMAP_NVS_KEY      "keymap" // v0.9.54：映射/宏单独存一个 NVS 键，不动 ParamBlob 布局
#define KM_MACRO_MAX        4       // 最多 4 条宏（与上位机四套方案无关，是终端同时可存的总数）
#define KM_STEP_MAX         8       // 每条宏最多 8 步
#define KM_MAP_NONE         0xFE    // 物理键屏蔽
#define KM_MAP_MACRO        0x80    // 置位表示映射到宏：低 4 位为宏下标 0..3
#define AP_OTA_PORT         80      // v0.9.50：纯 AP 模式下手机端 HTTP OTA 上传端口
// 2026-12-13：M15 精确实测 338 ms（停 ack 后回中），超 ≤300 ms 判据 38 ms。
//   根因是 300 ms 超时 + 100 ms 轮询量化 = 理论最坏 400 ms。
//   改为 200 ms 超时 + 50 ms 轮询 = 最坏 250 ms，留 50 ms 余量。
//   代价：连丢 2 个心跳就判断线，Wi-Fi 抖动可能误判闪断 —— 改后必须重测 M14 丢包率。
#define ACK_TIMEOUT_MS      200
#define LINK_LOST_MS        3000    // 仅用于判据②（AP 客户端数兜底）
#define LINK_CHK_MS         50      // 链路判定周期：要分辨 200 ms，50 ms 一轮
#define DRIFT_WIN_MS        60000   // 漂移统计窗口（M24：静置 60 s）
#define DRIFT_THRESH_MV     60.0f   // 中位漂移阈值 ≈ 2% 满量程（2900 mV），单位 mV

// —— v0.9.26 静置自动零点跟踪（缺陷 D1 的根治项）——
// 背景：12-13 实测零点在 10 分钟内移动 27—52 mV、跨轮可移动 150 mV，
//   一次性按 c/z 标定留不住，"松手角色自己走"必然复发（M23 也是同源）。
// 做法：只在【四轴都落在死区内（说明没人在推）+ 连续 2 s】时，才把中位朝实测值
//   以 1 mV/100 ms 的速度慢慢挪（10 mV/s）。因为此时输出本来就是 0，
//   挪中位不会在游戏里产生任何可见跳变 —— 这是"无感"的必要条件。
//   一有人在推（瞬时值超出 2 倍死区）立刻清零计时并停止跟踪，避免把推力当漂移吃掉。
// 不写 NVS：跟踪量只活在本次上电，掉电回落到 c/z 标定值。理由是避免每 100 ms
//   擦写 flash（NVS 寿命有限），而重新上电后 2 s 内又能自己收敛回来。
#define AUTOZERO_EN        1        // 1 = 默认开启（串口 g 可现场切换）
#define AUTOZERO_QUIET_MS   2000UL  // 静置多久才开始跟（太短会把推杆间隙当漂移）
#define AUTOZERO_STEP_MV    1.0f    // 每个 100 ms 周期的跟踪步长 → 10 mV/s
#define AUTOZERO_MAX_MV     250.0f  // 相对标定值的最大累计偏移，防止一路跑飞

// —— 体感通道（MPU6050 / GY-521，可行性报告 §2.1(8)、表 2.2 的 0xAA 帧）——
// 与 OLED 共用同一条 I2C（GPIO8/9）：OLED 在 0x3C、MPU 在 0x68，地址不冲突。
// 只在主帧之外另发 6 B 的 0xAA 帧（10 帧/s），不并入 16 B 主帧 —— 主帧长度是 M18
// 与上位机解析的既成约定，改长度会连带改两端，得不偿失。
#define VIBE_ENABLE      1
#define VIBE_ADDR        0x68
#define VIBE_HZ          100          // 采样率，与报告"100 Hz 读六轴"一致
#define VIBE_FRAME_MS    100          // 0xAA 帧周期 → 10 帧/s
#define VIBE_ALPHA       0.02f        // 互补滤波加速度权重：100 Hz 下 τ≈0.5 s
#define VIBE_TILT_MAX    30.0f        // 倾角量程 ±30°，超出只报饱和不外推
#define VIBE_TILT_DZ     6.0f         // 倾斜死区（报告 §2.3.2）
#define VIBE_FLICK_DPS   120.0f       // 甩动判据：合角速度 > 120 °/s
#define VIBE_FLICK_HOLD  300UL        // 甩动标志保持 300 ms，避免一帧就掉
#define VIBE_MAGIC       0xAA
#define VIBE_SIZE        6

// —— 四套参数档案（报告 §2.3.3「NVS 四套档案」）——
// A/B 两槽仍是"当前生效参数"的掉电副本，四套档案另存 p1..p4，互不影响：
//   串口 1..4 = 切到第 N 套（读 p N → 灌进运行时 → 顺手写成 A/B 的当前值）
//   串口 W    = 把当前参数存进第 N 套
// 这样 M33 的云端整包托管（只认 A/B 里的当前档案）完全不用改。
#define PROFILE_N        4
#define PROFILE_KEY_IDX  "pidx"       // 上次使用的档案号 1..4
#define PROFILE_KEY_TYPE "ptype"      // v0.9.33：当前生效档案的来源类型 0..4（0=未归档）
#define PROFILE_KEY_SEED "profv"      // v0.9.45：四套预设是否已写入 NVS（0/缺省=未写，1=已写）
#define PROFILE_SEED_VER 1            // 修改预设参数时递增，下一次上电自动重新灌入四套

#endif // CONFIG_H
