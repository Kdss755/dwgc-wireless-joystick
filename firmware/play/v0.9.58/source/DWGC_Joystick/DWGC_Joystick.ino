// ============================================================
// 无线体感游戏摇杆系统 —— 固件 v0.9.58
// 文件：DWGC_Joystick.ino（当前源码）｜ 对应归档：v0.9.58 见 firmware/releases/v0.9.58/（纯 AP / 联网版）
// 主控：ESP32-S3（N8R2），Arduino 框架，core esp32:esp32@3.3.10
//
// v0.9.58 的改动（2026-12-23，HID 节拍独立成任务 + 扳机 HID 死区）：
//   ① HID 发送从 loop() 搬到独立 FreeRTOS 任务 hidTask（core 1、优先级 4、vTaskDelayUntil 5 ms），
//      并改用 tud_hid_n_ready(0) + tud_hid_n_report() 非阻塞发送（与 USBHID::SendReport 内部
//      同一个 TinyUSB 调用，不再等主机完成回调最长 100 ms，也不排队补发）。
//      原因：v0.9.57 的 5 ms 节拍写在 loop() 里，会被主循环里的 Wi-Fi/UDP/串口打印和
//      SendReport 同步等待拖住；USBPcap 抓包实测主机侧只有约 88—110 条/s、静止段 P50 12 ms，
//      V-1/V-4a/V-7-A 均因此判 FAIL；
//   ② config.h 新增 HID_TRIG_DEADBAND=12（8 位 HID 计数）：|nt| < 12 归 0 后才参与 changed 判定。
//      原因：V-6 待机段 rx(扳机) 在 −9..+11 计数抖动，changed 不看死区，100 ms 心跳被反复打断
//      成 32.6 条/s（P95 104 ms、最长连续 ≤6 ms 报告 8 个）；只改 HID 上报，不改采样/UDP；
//   ③ 报文格式、HID 描述符、magic、ack 协议、pins.h 全部不变；UDP/CSV 发送判据与待机逻辑未改。
//
// v0.9.57 的改动（2026-12-22，HID 发送与 UDP 遥测门控解耦 + HID 侧 M11 埋点）：
//   ① config.h 新增 HID_PERIOD_US=5000：HID 手柄报告不再写在 UDP 发送判据
//      `if (now - tLastSend >= sendPeriod)` 内，改为 loop() 里独立 5 ms 相位累加节拍
//      （落后超 4 拍重锚），与 UDP 的 100 Hz / 10 Hz 自适应周期互不影响；
//   ② 取样本改用 copyLatestSample()，不推进 UDP 读指针 g_rd；断线回中仍只作用于
//      UDP（rx…rt），HID 仍取滤波原值 s.x…s.trig；
//   ③ 发送判据不变：轴值/按键有变化立即发 + 静止每 HID_HEARTBEAT_MS(100 ms) 心跳补发；
//      guard 仍为 HID_ENABLE 与 g_outMode != OUT_UDP；发送前先判 tud_mounted() 且
//      tud_hid_n_ready(0)，无 USB 主机（仅充电宝供电）时不调用 Gamepad.send()；
//   ④ 新增 HID 侧 M11 埋点（与 UDP 侧 g_keyPend 同构）：采样回调按键跳变时打点
//      g_hkeyEdgeUs，Gamepad.send() 成功返回后结算，k 打开时打印 `# hkey=%.2f ms btn=%u`
//      （去抖后采样→send 返回，不含 20 ms 去抖与上游 USB 轮询）；
//   ⑤ 16 B 报文格式、magic、心跳、ack 协议、HID 描述符与 pins.h 均未改。
//
// v0.9.56 的改动（2026-12-22，死区可调范围单一口径 + 删假宏 + 版本串单源）：
//   ① 死区可调范围统一到 config.h 的 DEADZONE_MIN_MV/DEADZONE_MAX_MV（29—145 mV，即任务书 M6
//      「2%—10% 可调、默认 5%」按 1450 mV 正向跨度折算）：串口 +/- 原钳 3%—8%（44—116 mV）、
//      UDP 0xA8 field=1 原收 10—400 mV，同一参数两条写入路径校验范围不一致；applyBlob 读档/
//      云端回灌时把越界旧值钳进范围并回写（calSane 仍按 10—400 mV 宽容旧档，避免整份拒读）；
//   ② 删除假宏 FILTER_MA_WIN（只被串口横幅打印用过，改它不改滤波；窗口本就固定 3 点），
//      横幅改打 MA=3；
//   ③ 版本串单源：串口横幅与 OLED 两处改用 FW_VERSION 宏，不再写死字面量。
//
// v0.9.55 的改动（2026-12-21，修 ota_crc 32 位溢出 + OTA 元信息回传物模型）：
//   ① 新增 onenetFindU32()（strtoll + 范围校验，支持十进制/0x/引号/{"value":n} 及补码负数），
//      ota_size、ota_crc 改用它；旧 onenetFindNum() 用 32 位 strtol，CRC32 ≥ 0x80000000
//      会被钳成 0x7FFFFFFF，导致合法包报 "crc xxxxxxxx!=7FFFFFFF"。
//   ② 新增 otaPublishMeta(cmdVal)：收到任一 OTA 字段（sawOta）后把
//      ota_url/ota_size/ota_crc/ota_cmd 上报到 property/post，物模型页不再显示 undefined。
//   ③ 版本串统一到 v0.9.55（config.h FW_VERSION/FW_VER_NUM、头部注释、OLED 两处、串口横幅）。
//
// v0.9.54 的改动（2026-12-20 晚，按键映射与宏下发终端 HID——任务书 2(2) 收口）：
//   ① 新增 0xAD/0xAE 协议：上位机把「3 只物理键映射 + 最多 4 条宏（每条 ≤8 步）」整包下发，
//      固件校验魔数/版本/CRC16/内容后写入 NVS 独立键 "keymap"（不动 92 B ParamBlob 布局）；
//   ② loop() 的 HID 输出改为走 kmApplyHid()：直接映射按住生效，宏按键按下上升沿触发、
//      按 10 ms 粒度推步（WAIT 步输出空掩码）；UDP 调试流的 buttons 仍是物理 A/B/C 原始位
//      （16 B 报文与手机/上位机物理键显示不变）；
//   ③ 未下发过映射时默认恒等（A→A B→B C→C），行为与 v0.9.53 完全一致。
//
// v0.9.53 的改动（2026-12-20，按用户拍板把扳机宏改为实测，并抽离 OneNET 凭据）：
//   ① 扳机默认标定改为 2026-12-10 第三轮实测：TRIGGER_CENTER_MV=1666、
//      TRIGGER_SPAN_MV=1469（前推）、TRIGGER_SPAN_NEG_MV=1646（回拉）；
//   ② OneNET 产品 ID/设备名/token 与热点密码从 config.h 抽到本地 onenet_secrets.h
//      （已 .gitignore，模板 onenet_secrets.example.h），公开源码只保留空占位；
//      ONENET_ENABLE=1 且缺少 onenet_secrets.h 时编译直接 #error 提醒。
//
// v0.9.52 的改动（2026-12-20，按用户拍板撤掉 11 dBm 限功率）：
//   setup() 与串口 w 两处删除 `WiFi.setTxPower(WIFI_POWER_11dBm)`，恢复 ESP32-S3 默认满功率
//   （WiFi.getTxPower() 回读 80 ≈ 20 dBm）。之前 12-16 因共用 USB 根集线器拉塌 5 V 而临时限到
//   11 dBm；用户确认交付固件不保留 11 dBm。若在弱 USB 口/共用集线器上再现 softAP 不发信标，
//   先换独立 USB 口或供电，再按注释里的顺序临时限功率。
//
// v0.9.51 的改动（2026-12-20，修复 App 校准引导实时 raw mV 只有一路非 0）：
//   field 11..15、串口 v、runCalibFromLatest() 原来用 `g_wr != g_rd` 判断“环形缓冲有无样本”；
//   但主循环发送遥测时会把 g_rd 追到 g_wr，手机 UDP 请求多半落在空环窗口，于是 raw 返回 0、
//   校准命令偶发报 no sample。现改为只要 g_wr != 0 就读取最近写入的一帧（copyLatestSample）。
//
// v0.9.50 的改动（2026-12-18，补手机 App 三项任务书功能所需固件接口）：
//   ① 0xA8/0xA9 参数协议扩展：field 10 校准命令（1=清极值、2=一键校准 c、3=只重取中位 z），
//      field 11..15 只读实时 raw mV（LX/LY/RX/RY/TRIG），供 App 校准引导页显示。
//   ② 新增 0xAB/0xAC 整包档案传输：按槽读取/写回 ParamBlob（92 B，带 magic/ver/CRC16/合理性校验），
//      供 App 本地 JSON 备份/恢复四套档案（不改当前运行参数，恢复后由 App 切回备份时的档案号）。
//   ③ 纯 AP 模式启用本地 HTTP OTA：POST /api/ota（multipart 固件文件 + size/crc32 查询参数），
//      边写 Update 边算 CRC32；校验失败 Update.abort() 不切启动分区，成功 Update.end(true) 重启。
//      该服务只在 ONENET_ENABLE=0 时编译，OneNET 固件仍走原有云端属性 OTA。
//
// v0.9.49 的改动（2026-12-17，对齐任务书两处硬缺口）：
//   ① 滤波改为「3 点滑动平均 + 一阶低通」组合（joystick_core.c）：先 3 点均值再 EMA，
//      总群延迟 = 5.0 ms + 1.41 ms ≈ 6.41 ms（仍 ≤7 ms 量化目标）；OLED/横幅同步显示新口径。
//   ② 出厂预设档案 2「精准」默认死区 90 mV → 73 mV（73/1450≈5.03%，对齐任务书默认 5%）。
//   ③ 版本串统一升到 v0.9.49（config.h、启动横幅、OLED 三处），OLED 原先停在 v0.9.45 一并修。
//
// v0.9.48 的改动（2026-12-17 晚，串口 C/S 恢复能力）：
//   ① 新增 profileClear()/profileReseedDefaults() 与串口大写 C/S：C 清空当前选中的档案槽
//      （先 1..4 选目标）并落盘，槽位变 empty；S 把 p1..p4 恢复为四套出厂差异化预设
//      （竞速 60 / 精准 90 / 格斗 105 / 自定义 75，均双模 mode=0）。
//   ② config.h 同步 FW_VERSION "v0.9.48" / FW_VER_NUM 948。
//
// v0.9.47 的改动（2026-12-17 下午，固定 AP 信道 ch11）：
//   WIFI_CHANNEL 固定为 11（实测 ch13 手机和电脑均扫不到 DWGC-AP，ch1 也出现手机扫不到）；
//   串口 w 回读 softap=1 ch=11 mode=2 txp=44 ps=0。
//
// v0.9.46 的改动（2026-12-17 下午，ONENET_ENABLE 默认关）：
//   #ifndef ONENET_ENABLE 默认改为 0（纯 AP 验收固件口径）；需要 M33 云端测试时显式
//   加 -DONENET_ENABLE=1 编译（APSTA 下 AP 信道跟随 STA 热点，不与固定信道 AP 混用）。
//
// v0.9.45 的改动（2026-12-17 中午，四套档案差异化出厂预设）：
//   ① 新增 ProfilePreset kProfilePresets[4] 与 profileSeedDefaultsIfNeeded()（NVS 标记 profv，
//      PROFILE_SEED_VER=1），首次烧录上电一次性灌入 p1..p4 四套预设，之后 App 修改不被覆盖。
//   ② 预设：p1 竞速 dz=60/knee=0.40/gain=0.30、p2 精准 dz=90/knee=0.45/gain=0.15、
//      p3 格斗 dz=105/knee=0.25/gain=0.25、p4 自定义 dz=75/knee=0.30/gain=0.15，均 mode=0 双模；
//      ParamBlob 92 B 布局与云端 cfg_p1..p4 协议不变。
//
// v0.9.44 的改动（2026-12-17 上午，AP 信道 ch1 → ch11）：
//   WIFI_CHANNEL 由 1 改回 11（用户实测 1 号信道手机扫不到 DWGC-AP），版本串四处升到 v0.9.44。
//
// v0.9.43 的改动（2026-12-16 夜，体感陀螺零偏校准 + 水平零位 Y）：
//   ① vibeBegin() 末尾采样 50 次静止均值记录陀螺零偏 g_vGxOfs/g_vGyOfs/g_vGzOfs，
//      vibeUpdate() 换算时减去零偏，并用相对零位的角判饱和/输出。
//   ② 新增 vibeZeroLevel() 与串口大写 Y：平放按 Y 取 20 次读数平均记作水平 0°，
//      互补滤波状态同步落到新零位；y 命令多打印 ofs=…/…。
//   ③ 0xAA 帧格式不变；版本串四处统一 v0.9.43。
//
// v0.9.42 的改动（2026-12-16 傍晚，AP 信道 ch11 → ch1）：
//   WIFI_CHANNEL 由 11 改为 1（手机实测 ch11 有同频强 AP CQUST-T -42 dBm 与本机 -41 dBm 几乎同强，
//   导致重传与 ack 超时；ch1 当时仅有 -81 dBm 弱 AP）；版本串四处升到 v0.9.42，报文/引脚/量程不变。
//
// v0.9.41 的改动（2026-12-16 下午，WiFi 发射功率限到 11 dBm）：
//   setup() 与串口 w 重试分支在 WiFi.mode(WIFI_AP) 后加 WiFi.setTxPower(WIFI_POWER_11dBm)，
//   避免 20 dBm 峰值约 350 mA 在与手机充电共用 USB 根集线器时拉塌 5 V（表现为 softAP=1 不发信标）；
//   11 dBm 峰值约 200 mA，5 m 链路仍有约 35 dB 余量；版本串四处升到 v0.9.41。
//
// v0.9.40 的改动（2026-12-16 中午，修扳机跨度被学小）：
//   ① applyExtremes() 采纳扳机单侧跨度的门槛由 >50 mV 提高到实测 ∈[0.9×标称 1305, 2×标称 2900] mV，
//      未达保留原值并打印 kept: sweep not full。
//   ② applyBlob() 读到越界跨度回退标称 1450 并回写（persist=true 时 saveParams()），旧档切一次自动治愈。
//   ③ v 命令新增 # trig cal: center=… span-=… span+=… dead=… invert=… (nominal 1450/1450)。
//
// v0.9.39 的改动（2026-12-16 上午，档案内改参持久化）：
//   handleParamReq() 写 field=1 死区 / field=2 输出模式在 saveParams() 之后，若当前处于
//   命名档案（g_profType 1..4）追加 profileSave(g_profType) 回写该档案槽；未归档（0）只改当前值。
//
// v0.9.38 的改动（2026-12-15 夜，0xA8/0xA9 参数协议与手机补发）：
//   ① 新增 PARAM_REQ_MAGIC 0xA8 / PARAM_RSP_MAGIC 0xA9，8 B 定长：
//      A8 seq cmd field valL valH 0 0 / A9 seq field valL valH result 0 0；
//      cmd 0 读 1 写，field 1 死区/2 模式/3 供电轨/4 档案/6 版本号，result 0 成功/1 无字段/2 越界/3 空档案。
//   ② 接收循环记 g_peerIp/g_peerPort/g_peerMs（5 s 有效），udpSendTelemetry() 先发 HOST_IP，
//      peer 不同再补发一份，手机与电脑可同时在线。
//   ③ 死区/模式写后 saveParams() 落 NVS；切档案调 profileLoad()，空槽返回 3 且只改目标套不动参数。
//   ④ FW_VERSION "v0.9.38"、FW_VER_NUM 938，手机端 field=6 直接显示 v0.9.38。
//
// v0.9.37 的改动（2026-12-15 傍晚）：
//   仅版本号递增到 v0.9.37，功能与 v0.9.35 的 OTA 升级/异常回退一致（用于验证回退到上一槽）。
//
// v0.9.36 的改动（2026-12-15 傍晚）：
//   仅版本号递增到 v0.9.36，功能与 v0.9.35 的 OTA 升级/异常回退一致（用于验证 v0.9.35→v0.9.36 升级）。
//
// v0.9.35 的改动（2026-12-15，任务书 2(4) 下半段：升级包与异常回退）：
//   ① 物模型新增 ota_url / ota_size / ota_crc / ota_cmd（rw）+ ota_state（r）。
//   ② 云端下发 url+size+crc 元信息，再下发 ota_cmd=1 触发；OTA 跑在独立任务里，
//      主循环与 200 Hz 采样不受影响。
//   ③ 升级包写进**另一个** app 槽（分区表本来就是 otadata + ota_0/ota_1 双槽），
//      边收边算 CRC32；长度或 CRC 不符就 Update.abort()、**不切换启动分区**，
//      老固件照常跑 —— 这就是"升级异常回退"的自动那一半。
//   ④ 全对才 Update.end(true) 置启动分区并重启，重启后 fw_ver 自动报到新版本。
//   ⑤ 串口新增 R：手动把启动分区切到另一个槽再重启（升级后跑不顺时用）。
//   ⑥ `i` 补打 STA IP 与 MQTT 状态——原来只打 softAPIP（恒 192.168.4.1），会误判"没联网"。
//
// v0.9.34 的改动（2026-12-15，修「四套只能存一套」的设计缺陷）：1-4 撞到空槽时不再拒绝，
//   而是把该槽设成目标套（参数不动），接着 W 就能把当前参数存进去。
//
// v0.9.33 的改动（2026-12-15，给「当前生效档案」补一个类型标签）：
//   ① 物模型新增 cfg_type（string/32/r）：值是 "p1-竞速" / "p2-精准" / "p3-格斗" /
//      "p4-自定义" / "未归档"，说明云端那条 cfg_archive 是哪来的一套。
//   ② 机内新增 NVS 键 ptype（0..4）：0 = 未归档（空板自动标定、云端下发恢复），
//      1..4 = 当前生效档案来自第 N 套。与 pidx 分开存——pidx 是 W 的落点，只能是 1..4。
//   ③ 切套（1..4）、存档（W）都会刷新 ptype；云端下发档案时置 0。
//   ④ 开机横幅的 prof 行多打一段 type=…，E / F 两条上报都带 cfg_type。
//
// v0.9.32 的改动（2026-12-15，任务书 2(4)「云端配置档案」补齐上半段）：
//   ① 物模型新增 cfg_p1..cfg_p4 四条 string/256/rw：四套命名档案分别上云，
//      不再只有"当前生效"那一套（cfg_archive 仍是当前生效快照，语义不变）。
//   ② 串口新增 'F'：把 p1..p4 中**有效**的套一次全推到 cfg_p1..cfg_p4，并带 fw_ver。
//      空套跳过（不推 184 个 0）。'E' 仍只导当前生效那套到 cfg_archive。
//   ③ 下发解析重写：一条 set 可以同时带 cfg_archive 与 cfg_p1..cfg_p4，
//      逐键校验（magic/ver/CRC/calSane），任何一个不合法只跳过它；
//      只有 cfg_archive 落盘才重启，纯档案下发不重启（用 1..4 切）。
//   ④ 所有上报都带 fw_ver（物模型里原来建了属性却从没上报过）。
//   ⑤ MQTT 缓冲 512 → 1400 B、接收缓冲 384 → 1200 B，四套同发约 900 B。
//
// v0.9.31 的改动（2026-12-15，串口指令全量自检 + 三个缺陷）：
//   ① D7 体感悬空判据**首次上板**（12-14 已写代码、当时没来得及烧）：WHO_AM_I 读回
//      0x00/0xFF 判悬空，配置完再真读 14 B，全 0x00 或全 0xFF 同样判悬空。
//   ② D8 修 'x' 首行 el_us 溢出：g_stepT0Us 在采样任务取 now 之后才赋值，第一拍
//      算出负数被当成 uint32（实测打出 4294966514）。现在把超半周的值钳成 0。
//   ③ D9 修 'x' 结束后无条件打开 CSV：进自测前记住原状态，结束时按原值恢复，
//      不再把用户已经关掉的 CSV 又打开。
//   ④ D10 导出口径改纯落盘值：fillBlob 的四个中位取 g_zeroBase（按 c/z 标定出来的
//      零点），不再取含本次上电自动零点跟踪量的 g_cal.off_*。改前同一块板两次 E
//      会得到不同 crc（486E → 0963），云端快照不可复现。
//
// v0.9.30 的改动（2026-12-14 深夜，体感通道 MPU6050 + 四套参数档案）：
//   ① config.h 新增体感段（VIBE_ENABLE/VIBE_ADDR 0x68/VIBE_HZ 100/VIBE_ALPHA 0.02f/
//      VIBE_TILT_MAX 30/VIBE_TILT_DZ 6/VIBE_FLICK_DPS 120/VIBE_MAGIC 0xAA/VIBE_SIZE 6）
//      与档案段（PROFILE_N 4、PROFILE_KEY_IDX "pidx"）。
//   ② vibeBegin()/vibeUpdate()/vibePrint()：100 Hz 读 0x3B 起 14 B，互补滤波 α=0.02，
//      输出 6 B 0xAA 帧（pitch/roll int8、ω 4°/s 一格、status），10 帧/s；不并入 16 B 主帧。
//   ③ applyBlob() 从 loadParams() 抽出，新增 profileSave/profileLoad/profileList 等四套档案接口
//      （p1..p4 存四套，A/B 两槽仍是当前生效的掉电副本）；串口 1..4 切档、W 存档、P 列表、y 体感自检。
//   ④ vibeBegin() 增加 WHO_AM_I 0x00/0xFF 与 14 B 全 0x00/0xFF 两道悬空判据（缺陷 D7），
//      避免 I2C 悬空假 ACK 时误报 mpu6050 ok。
//
// v0.9.27 的改动（2026-12-13，M8 群延迟实测）：
//   新增串口 'x' 阶跃自测：向 LX 通道在滤波前注入 1650→2650 mV 理想阶跃
//   （2 s 上跳、6 s 回落、10 s 结束），走同一条 EMA → 归一化路径，以 200 Hz
//   逐拍打印 "STEP,el_us,raw_mv,filt_mv"。目的是把 M8 从"按 α 折算的 4.8 ms"
//   变成实测量 —— 11-30 预研那组 τ=23.2 ms 是 STM32F407/100 Hz 的产物，
//   τ 与群延迟是两个量，不能直接拿来判 S3 的 M8。
//   自测期间自动：关 CSV、停极值累计、冻结自动零点跟踪，避免污染标定与测到补偿后的曲线。
//
// v0.9.26 的改动（2026-12-13，缺陷 D1 根治）：
//   ① TRIGGER_DEAD_MV 25 → 70 mV。依据 12-13 静置 30 s 抓包：扳机 1.13% 帧漏出
//      单发尖峰（最大 −43 码 ≈ 85 mV 输入），25 mV 盖不住。
//   ② 新增静置自动零点跟踪：四轴都在死区内且连续 2 s 后，以 10 mV/s 把中位
//      朝实测值微调，上限 ±250 mV。此时输出本来就是 0，挪中位不会造成可见跳变。
//   ③ 漂移检测（M24）的基准改为"标定零点"g_zeroBase，与跟踪量分离 ——
//      否则自动补偿会把漂移告警一起抹掉，M24 变成永远不报的假达标。
//   ④ 串口新增 g 键切换跟踪开关（验证 M24 时要关掉才能看到真实漂移）。
//
// v0.9.25 的改动（2026-12-13，M15 断线检出提速）：
//   ① 12-13 实测：停回 ack 后 338 ms 才回中，超 M15「≤300 ms」判据 38 ms。
//      根因是 ACK_TIMEOUT_MS=300 与 LINK_CHK_MS=100 叠加 → 理论最坏 400 ms。
//      改为 200 + 50 → 最坏 250 ms。M17 回中仍是 1 帧，不受影响。
//   ② 本版 WIFI_LEGACY_ONLY 关回 0：为了把「ack 判据提速」和「11g 对照」
//      分开归因，M14 的 legacy 对照留到下一版单独做。
//
// v0.9.24 的改动（2026-12-12 夜，M14 对照实验 + 横幅版本号补齐）：
//   ① config.h 新增 WIFI_LEGACY_ONLY，置 1 时 softAP 之后调
//      esp_wifi_set_protocol(WIFI_IF_AP, 11B|11G)，AP 只跑传统速率，不开 11n，
//      从而关掉 A-MPDU 聚合与块确认。用途：验证 12-12 的 5 m 长尾（max 40+ ms、
//      偶发 60 s 黑洞）是否来自聚合重传。横幅新增 `# wifi: legacy_only=1 ...` 一行作证据。
//   ② 横幅与 OLED 的版本号此前停在 v0.9.19（v0.9.20—v0.9.23 只改了日志文案没升版），
//      本次统一报到 v0.9.24 —— 以后靠横幅就能确认板上到底跑的是哪一版。
//
// v0.9.18 的改动（2026-12-12，按键响应 M11）：
//   M11 要求按键响应 ≤20 ms，此前零样本。口径：采样回调发现 buttons 跳变即记 micros()，
//   该帧 endPacket() 返回后算差值 —— "按键被采样到 → 报文出队"。不含物理按下到被采样
//   （≤5 ms，200 Hz）与空口传输（1 m 约 2—5 ms），报告须写明。
//   ① 采样回调加跳变打点（prevBtn 比较），主循环发帧后结算。
//   ② hz 行新增 key_n / key_avg_us / key_max_us / key_last_us（按秒开窗，last 保留）。
//   ③ 报文格式不变，上位机与脚本无需改。
//
// v0.9.17 的改动（2026-12-12，M2 帧率）：
//   实测只有 95 fps，而采样侧 dt_us avg=5000、drop=0 一直干净。定位在发送相位：
//   原来发完一帧写 tLastSend = now，把主循环每轮的固定迟到（OLED + 统计 + Wi-Fi 轮询，
//   0.5—1 ms）全额累加进每个周期且永不补偿，10000/(10000+~500) ≈ 95 Hz，与实测吻合。
//   ① 改为相位累加 tLastSend += sendPeriod，落后超 4 个周期才重锚，平均正好 100 Hz。
//   ② hz 行新增 tx=（每秒实发数据帧数），M2 由串口自证，不再靠上位机数帧（混丢包）。
//   ③ 报文格式不变，PACKET_SIZE 16、PACKET_VERSION 2，上位机与脚本无需改。
//
// v0.9.16 的改动（2026-12-11，RTT 观测）：
//   M12/M13 要的是"端到端延迟"，而 16 B 报文没有时间戳，上位机只知道"什么时候收到"。
//   加时间戳也解决不了：两端时钟无共同原点，50 ppm 晶振偏差 10 min 漂 30 ms，
//   正好是 M12 上限（35 ms）的量级。故改用往返时间：心跳发出记 micros()，
//   收到 ack 相减，单向延迟 ≈ RTT/2。
//   ① hz 行新增 rtt_us min/avg/max/n（每秒一段统计窗）。
//   ② 新增 l 命令：逐包打印 # rtt=x.xxx ms，用于导出分布算 P50/P95/σ。
//   ③ 不动报文格式，PACKET_SIZE 仍 16、PACKET_VERSION 仍 2，上位机与所有脚本无需改。
//
// v0.9.15 的改动（2026-12-10，标定防呆）：
//   事故：摇杆/扳机悬空时 ADC 五路同时读满 3135 mV，此时按 z 把"悬空满值"
//   当中位存进 NVS，重启后整机标定全废。
//   ① readSlot() 加 calSane()：中位不在 0.2—2.95 V、扳机行程 <50 mV、
//      死区不在 10—400 mV 的槽一律判无效，自动回落到另一槽。
//   ② saveParams() 写前同判据，不合理直接拒写，不再覆盖好的那份。
//   ③ 新增 v 命令：回读六路原始 mV + 当前中位，接线脱开一眼可见。
//
// v0.9.14 的改动（2026-12-10，待机终于能进）：
//   ① 根因：扳机静止残差实测 −8（中位漂移约 37 mV，越过 25 mV 死区），
//      采样回调每 5 ms 刷一次"有人在用"，30 s 待机永远不触发。
//      g_idleEn 改成 1 也没用，问题在活动判据而不在开关。
//   ② 活动判据加 ACTIVITY_MIN=16 计数（摇杆 0.8%、扳机 1.6% 满量程）。
//   ③ 新增 z 命令：只重取五路中位，不动实测量程。
//      （c 会连极值一起写，上电没推到底就用 c 会把实测端点退回标称。）
//
// v0.9.13 的改动（2026-12-10，恢复必达项）：
//   g_idleEn 0→1。v0.9.5 关掉待机是为了排查"休眠把 WiFi 弄掉"，
//   而 AP 不可见的真因是 NVS 半写（erase-flash 后恢复），与休眠无关。
//   排查已闭合，恢复 30 s 待机 + 15 min 深度休眠（任务书 1(6)、M28）。
//   横幅加 idle= 回读，避免以后再出现"以为开着其实关着"。
//
// v0.9.12 的改动（2026-12-10，极性定稿）：
//   ① TRIGGER_INVERT 1→0。上机实测：本机扳机推下时电压是升高的，
//      置 1 反而让推下变负；串口 t 切到 0 后方向正确，这里固化为默认值。
//   ② 启动横幅加 tinv=/axinv= 回读，烧完不用再推一遍才知道极性。
//   摇杆 X 的 JS_AXIS_INV_MASK=0x05 经实测正确，保持不变。
//
// v0.9.11 的改动（2026-12-10）：
//   ① js_trigger_out() 的跨度选侧修正：原先 invert=1 时"-d"的符号决定用哪侧跨度，
//      而物理行程是 center→下 1646 mV、center→上 1469 mV，不对称。
//      结果推到底提前饱和、另一侧永远到不了满偏。改为按 raw 的物理方向选 span。
//   ② 新增串口 t 命令：运行时翻转扳机方向，不必改宏重烧（不落盘）。
//
// v0.9.10 的改动（2026-12-10，按实测方向翻转符号）：
//   ① 两只摇杆的 X 翻符号：JS_AXIS_INV_MASK=0x05（bit0 左X、bit2 右X）。
//   ② 扳机翻符号：TRIGGER_INVERT 0→1，推下 T 由负变正。
//   翻转统一放在 js_map() 末尾，一处覆盖 OLED/CSV/UDP/HID，不动中位与跨度。
//
// v0.9.9 的改动（2026-12-10，修 OLED 轴值恒为 0）：
//   oledDraw() 原来画 pkt.x/pkt.y/pkt.trig，而 pkt 是断链回中后的对外报文。
//   裸板无客户端时 g_linkLost=1，屏幕上五个通道全显示 0，看起来像推杆失灵；
//   实际 ADC 与 UDP/CSV 数据一直正常。改为直接读环形缓冲里最新一帧原始值。
//
// v0.9.8 的改动（2026-12-10，针对"AP 模式省电导致的信标停发 + 主循环被 endPacket 钉住"）：
//   WiFi.setSleep(false)（等价 esp_wifi_set_ps(WIFI_PS_NONE)）：AP 场景关掉 modem sleep，
//     信标不再间歇停发，握手不再卡在 authenticating；串口 ap 行新增 ps= 回读。
//   发送周期自适应：有客户端 100 Hz（指标口径不变），无客户端降到 10 Hz 保活，
//     避免对着空口灌 100 Hz 把 TX 队列堵死。
//   endPacket() 计时：单次阻塞 >20 ms 计入 g_txStall，串口 hz 行新增 stall= / stallmax_ms=。
//
// v0.9.7 的改动（2026-12-10，针对 100 帧/秒 UDP 在 2.4GHz 上大面积丢包）：
//   现场信道扫描：ch1 有 8 个 AP、ch6 有 5 个、ch11 只有 2 个。AP 原用默认信道 1，
//   1m 距离实测双向到达率只有 35%-40%（ack 700 个只回 245，UDP 丢 59%）。
//   改为固定信道 11、最多 2 个客户端。信道由 config.h 的 WIFI_CHANNEL 控制。
//
// v0.9.6 的改动（2026-12-09，针对"softAP 报成功但射频不发信标"）：
//   根因已定位：Wi-Fi 驱动的持久化配置（NVS 命名空间 nvs.net80211）或 PHY 校准数据
//   （命名空间 phy）在半写状态下损坏。驱动据此初始化，AP 状态机成立、softAP() 返回
//   true、AP_START 事件照发，但射频不发信标，手机和电脑一个都搜不到。全片 erase-flash
//   让 NVS 重建后立即恢复。反证：同一块板当 STA 去连手机热点，能关联并拿到 IP，
//   说明 PA 与天线都是好的。成因最可能是 12-05 那次每 0.8 s 的复位循环
//   （或任何一次写 NVS 时被拔电）把持久化配置写到一半打断。
//   四处改动：
//     1) setup 里先 WiFi.setPersistent(false) 再 WiFi.mode(WIFI_AP)。SSID 与密码是
//        编译期常量（config.h），本就不需要跨重启保存；置 false 等价于
//        esp_wifi_set_storage(WIFI_STORAGE_RAM)，此后驱动不再往 NVS 写 Wi-Fi 配置，
//        从源头掐掉这条损坏路径（依据：ESP-IDF esp_wifi_set_storage 文档，
//        "The default value is WIFI_STORAGE_FLASH"）。
//     2) 新增串口命令 p：清掉 nvs.net80211 与 phy 两个命名空间后自动重启，让
//        esp_wifi_init 读到空配置并重跑 PHY 校准。只动这两个系统命名空间，
//        不碰 "dwgc" 里的摇杆标定 —— 这正是它比 erase-flash 强的地方。
//     3) 标定参数改为双份快照（cfgA/cfgB）+ CRC16 + 写入序号：每次覆盖较旧的那份，
//        上电取 CRC 正确且序号最大的那份；写坏一份不影响开机，两份都坏才回落默认值。
//     4) 写 NVS 前检查 3V3 轨电压，低于 3.0 V 直接拒写 —— 弱电是半写的第一诱因。
//
// v0.9.5 相对 v0.9.4 的唯一改动（2026-12-09）：
//   g_idleEn 默认值由 1 改为 0 —— AP 不可见的排查期，先把 30 s 待机与 15 min
//   深度休眠整段关掉，排除"休眠导致 WiFi 掉线"这个假设。复位后也不再自动进待机。
//   v0.9.13 已改回 1：AP 根因是 NVS 半写、与休眠无关，排查结论落定，恢复必达项。
//
// v0.9.4 相对 v0.9.3 的唯一改动（2026-12-09）：
//   AP 启动结果可见。原代码 `WiFi.softAP(...)` 的返回值被丢掉，而横幅里的
//   `AP=... IP=192.168.4.1` 取自 softAPIP()——那是 netif 上配置的静态地址，
//   softAP 启动失败也照样返回 192.168.4.1，于是出现了和 `# oled: ok` 同类的假阳性：
//   串口说 AP 正常，手机和电脑却一个信标都收不到。改动：
//     1) setup 里保存 softAP 的 bool，横幅后补一行 `# ap: softap=? ch=? mode=?`
//     2) 新增串口命令 w：当场重试一次 softAP 并打印结果，不必断电重启
//
// v0.9.3 相对 v0.9.2 的唯一改动（2026-12-08）：
//   HID 的 changed 判据补上按键。原来只比五个轴，按键靠 100 ms 心跳兜底，
//   短于 100 ms 的快按可能整个落在两次心跳之间而上位机收不到（"点了没反应"）。
//
// v0.9.2 相对 v0.9.1 的唯一改动（2026-12-08）：
//   串口 CSV 由打印 rx..rt 改为打印原始滤波值 s.x..s.trig。原写法继承"断线回中"，
//   无客户端连 AP 时 g_linkLost=1，CSV 五轴恒为 0，串口无法用于满量程标定
//   （每次量程都得先把电脑连上 AP，而连上就断外网）。断线回中仍只作用于 UDP/HID。
//
// v0.9.1 相对 v0.8 的改动（2026-12-04，逐条对齐《课题任务书》第三部分 1(1)—1(7)）：
//   1) 任务书 1(3) 双模可切换：新增输出模式三档 BOTH/HID/UDP，串口 m 键循环切换；
//      原来两路同时输出，虽然都能用，但"同时"不等于任务书要求的"可切换使用"。
//   2) 任务书 1(4) 心跳/断线/回中：新增 16 B 心跳帧（magic 0xA6，100 ms 一发）；
//      上位机每收到一个心跳回 2 B ack（0xA7），固件 300 ms 收不到即判为断线
//      （= 连续丢 3 个心跳，对齐方案书 M15），数据帧轴值强制归零（否则重连后角色
//      会继续往最后方向走）；ack/客户端一回来立刻恢复，不做重连冷却。
//      不用 softAPgetStationNum() 判 300 ms：AP 的 station 表要等 inactivity 超时
//      才更新（默认可达数分钟）。不发 ack 的老客户端退回「无客户端 + 3 s」兜底。
//   3) 任务书 1(5) 零点 + 极值：除 c 键标中位外，采样回调持续跟踪四轴与扳机的
//      实际端点，c 键按下时一并写入校准曲线；串联 r 键可清空重学。
//      器件个体差异（电位器两端到不了 0/3100）由此得到补偿。
//   4) 任务书 1(5) 漂移检测（方案书 M24）：静止样本慢平滑，偏移超 60 mV 且持续
//      60 s 判漂移，随心跳上报 + 串口告警 + RGB 紫灯。
//   5) 任务书 1(6) 电量与电源管理：OLED 显示供电电压/链路/轴值/死区/漂移；
//      板载 WS2812 做本地颜色提示（绿正常/黄断链/红低电/紫漂移）；
//      30 s 无操作进待机（关屏 + 停上报，动一下即恢复，对齐 M28），15 min 自动关机
//      （深度休眠约 10 µA）；串口 s 键可整段关掉待机逻辑（装机/长跑数据用）。
//      注：分压当前接 3V3 轨（LDO 输出恒定），只能判供电中断，算不出电池容量；
//      改接电池正极后把 VBAT_SRC 置 1 即可显示百分比，见 config.h。
//   6) 任务书 1(7) 参数断电保存：校准值、极值、死区、折线参数、输出模式全部
//      存 NVS（Preferences），上电自动加载；版本号不符则退回编译期默认值。
//
// v0.8 相对 v0.7 的改动（2026-12-04，原理性修正，均为任务书/方案书口径对齐）：
//   1) 死区由「每轴独立 = 方形」改为「两轴联合 = 圆形」，对齐任务书 3(2)；
//   2) 映射由「单段线性」改为「两段折线」，对齐任务书 3(3)；
//   3) 轴归一化基准由 3300 mV 改为 3100 mV —— 11 dB 饱和点，否则正向只到 87.7%；
//   4) OLED 的 I2C 从 GPIO16/17 回到 GPIO8/9 —— GPIO16 是板载 WS2812 灯的数据脚；
//   5) 'c' 键重标扩展到扳机中位（原来只标四轴，扳机中心一直是编译期常数）；
//   6) 死区 120→75 mV（对齐 M6 默认 5%），扳机死区 120→25 mV（原值占实测行程 23%）；
//   7) 按键改 20 ms 消抖（M11）——原实现裸 digitalRead，200 Hz 采一次按会读到多次跳变；
//   8) 接上 VBAT_LOW_MV 告警 + 每秒打印轨电压（任务书 3(6)；原宏定义了但从未消费）；
//   9) 死区运行时 +/- 步进可调（M6 的"3%—8% 可调"原来只是编译期常量）；
//  10) 环形死区改在 **mV 空间**判定 —— 量程 0—3100 / 中位 1650 使正向只剩 1450 mV、
//      负向有 1650 mV，归一化空间判会把死区拉成水滴形；同时沿方向求 r_max 保证两端精确满偏。
//      扳机与单轴的归一化分母同步扣死区，否则满偏只能到 98.3%/91.7%（见 joystick_core.c）。
//
// v0.7 相对 v0.6 的改动：
//   4) readMvStable()：同一 ADC 通道连读 3 次、只取末次，压 KY-023 高源阻抗带来的
//      跨通道串扰。单路耗时约 ×3，setup 里的耗时自测循环 N 由 200 降到 70；
//      每秒统计行的 cost= 必须与自测同一种读法，否则耗时会偏小约 3 倍。
//      串扰改善幅度与新的单次采齐耗时均待上板实测，不写死预期值。
//
// v0.6 相对 v0.5 的三处结构性改动：
//   1) 采样从 loop() 轮询搬到 esp_timer 周期回调（200 Hz，5 ms），抖动由固件自测并每秒打印；
//   2) 信号处理全部抽到 joystick_core.c（纯 C、无 Arduino 依赖），可单独在 PC 上做单元测试；
//   3) 新增 USB HID 手柄（TinyUSB 复合设备，CDC 串口 + 手柄共存），插上电脑即是标准手柄。
//
// 编译口径（缺一不可）：
//   FQBN esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=cdc,FlashSize=8M,PSRAM=enabled
//   USBMode 必须是 default(USB-OTG/TinyUSB)，硬件 CDC+JTAG 模式下没有 HID 栈。
//
// 串口指令（115200）：
//   c = 一键校准（当前姿态标零点 + 已累计的极值一起写入，并落盘 NVS）
//   r = 清空极值跟踪（换了电位器或曲线被误操作带偏时用），推满各轴后再按 c
//   m = 循环切换输出模式 BOTH → HID → UDP（任务书 1(3)）
//   q = 开/关 CSV 打印
//   i = 网络信息（IP / 客户端数 / 剩余堆）
//   s = 开/关无操作待机与自动关机（默认关，见 v0.9.5 说明；敲 s 是打开）
//   p = Wi-Fi NVS 急救：清 nvs.net80211 与 phy 两个命名空间后自动重启（v0.9.6）
//       遇到"softAP=1 但手机电脑都搜不到"时先敲这个，别再 erase-flash 全片重烧
//   + / - = 死区半径 ±15 mV（钳在正向跨度的 3%—8%，任务书对应方案书 M6）
// 报文：16 B 数据帧（magic 0xA5）+ 16 B 心跳帧（0xA6）+ 2 B ack（0xA7，上位机→设备）
//       三种同端口 4210，按首字节 magic 分流
// ============================================================
#include <WiFi.h>
#include <WiFiUdp.h>
#include <Preferences.h>
#include "nvs.h"
#include "USB.h"
#include "USBHIDGamepad.h"
#include "tusb.h"            // v0.9.57：tud_mounted()/tud_hid_n_ready() 主机在线判断
#include "esp_timer.h"
#include "driver/rtc_io.h"  // v0.9.23：深睡前把按键上拉搬到 RTC 域，否则睡下去立刻被"按下"叫醒
#include "esp_wifi.h"       // v0.9.24：WIFI_LEGACY_ONLY 用 esp_wifi_set_protocol 关掉 11n
#include "esp_sleep.h"
#include "esp_ota_ops.h"     // v0.9.46：串口 R 回退命令在 ONENET_ENABLE=0 时也要用到分区 API
#include <Update.h>          // v0.9.50：纯 AP HTTP OTA 与 OneNET 云端 OTA 共用
#include "esp_rom_crc.h"     // v0.9.50：边收边算 CRC32
#include "pins.h"
#include "config.h"
#include "joystick_core.h"

#if OLED_ENABLE
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#endif

#if ONENET_ENABLE
#include <PubSubClient.h>   // v0.9.28：M33 档案云端托管，默认关，-DONENET_ENABLE=1 才编进来
#include <HTTPClient.h>      // v0.9.35：OTA 拉升级包
#else
#include <WebServer.h>       // v0.9.50：纯 AP 本地 HTTP OTA（手机 App 上传 bin）
#endif

// ---------------- 报文结构（必须与上位机一致，按字节对齐） ----------------
struct __attribute__((packed)) Packet {
  uint8_t magic;    // 0xA5
  uint8_t id;       // 设备号
  uint16_t seq;     // 包序号，用于丢包统计
  int16_t x;        // 左摇杆 X，已去中位，范围 ±2000
  int16_t y;        // 左摇杆 Y
  int16_t x2;       // 右摇杆 X
  int16_t y2;       // 右摇杆 Y
  int16_t trig;     // 扳机行程，中位 0，前推 +1000 / 回拉 −1000
  uint8_t buttons;  // bit0=A bit1=B bit2=C
  uint8_t vbat;     // 供电电压，单位 0.1 V（120 → 12.0V，表内分压后×2）
};

// ---------------- 全局对象 ----------------
USBHIDGamepad Gamepad;
WiFiUDP udp;
Packet pkt;
uint16_t seq = 0;

// 处理核心的状态（全部在采样回调里写，主循环只读环形缓冲）
static JsFilter g_filt;
static JsCalib g_cal;
static JsConfig g_cfg;
static float g_alpha = 1.0f;

// ---------------- 采样环形缓冲（单生产者 / 单消费者，无锁） ----------------
// 生产者 = esp_timer 回调，消费者 = loop()。容量取 2 的幂，索引用掩码。
#define RING_CAP 256
typedef struct {
  uint32_t t_us;               // 采样时刻
  int16_t x, y, x2, y2, trig;  // 已映射的轴值
  uint8_t buttons, vbat;
  float raw[6];  // 原始 mV，供 'c' 重标定使用
} SampleRec;

static SampleRec g_ring[RING_CAP];
static volatile uint32_t g_wr = 0, g_rd = 0, g_drop = 0;

// v0.9.51：取最近一帧“已写入”样本。不能用 g_wr != g_rd 判有无样本：
// 主循环发送遥测时会推进 g_rd，参数/校准请求多数落在 g_rd == g_wr 的窗口，
// 旧判断会误以为空环 → field 11..15 返回 0、校准报 no sample。环形槽内容在 g_rd 推进后仍在，
// 只有 g_wr == 0（采样任务还没跑过）才真的没有样本。
static bool copyLatestSample(SampleRec *out) {
  uint32_t wr = g_wr;
  if (wr == 0) return false;
  __sync_synchronize();
  *out = g_ring[(wr - 1) & (RING_CAP - 1)];
  return true;
}

// ---------------- 采样质量统计（每秒清零打印一次） ----------------
static volatile uint32_t g_dt_min = 0xFFFFFFFF, g_dt_max = 0;
static volatile uint32_t g_dt_sum = 0, g_dt_n = 0;
static volatile uint32_t g_last_us = 0;
static volatile uint32_t g_hz_count = 0;
static uint32_t g_sampleCost = 0;  // 单次采齐 6 路 ADC 的实测耗时（µs），setup 里测一次

// 供电电压与低压标志（任务书 3(6)：显示电量、低电量提醒）
// VBAT_LOW_MV 之前只定义未消费，等于"有阈值没告警"，这里补上判定回路。
// 带回差：低于阈值置位、高于阈值 +100 mV 才清除，避免在边界上每秒翻转。
static volatile float g_railMv = 0.0f;  // 3V3 轨电压（分压点 × VBAT_DIVIDER）
static volatile uint8_t g_batLow = 0;

// 无操作计时（任务书 1(6)：无操作休眠与自动关机）
// 由采样回调刷新（只要有任一轴出死区或有按键按下），主循环只读。
static volatile uint32_t g_lastActivityMs = 0;
static volatile uint8_t g_standby = 0;  // 1 = 待机：关屏、停上报
static uint8_t g_idleEn = 1;            // v0.9.13 恢复默认开：任务书 1(6)/M28 依赖它。
                                        // 装机调试或长跑采数据时按串口 s 临时关掉。
                                        // 排查结束后必须改回 1 —— 任务书 1(6) 与 M28 依赖它，改回前不得交付。

// OLED 状态显示（任务书 1(6)：显示电量、无线异常本地提示）
#if OLED_ENABLE
static Adafruit_SSD1306 g_oled(128, 64, &Wire, -1);
static bool g_oledOk = false;  // begin() 失败就整块功能降级，不影响摇杆
static bool g_oledOn = true;   // 待机时关屏省电
static uint32_t tLastOled = 0;
#endif

const uint32_t SEND_PERIOD_US = 1000000UL / TELEMETRY_HZ;
// v0.9.8：没有客户端时的发送周期。有人听 100 Hz，没人听降到 10 Hz。
// 2026-12-10 复核 udp_log.csv 发现 4 次主循环卡 2 s、seq 完全停滞，
// 原因是空口没有接收方确认时 udp.endPacket() 会把 TX 队列堵住。
const uint32_t SEND_PERIOD_IDLE_US = 100000UL;  // 无客户端保活 10 Hz
const uint32_t CLIENT_GRACE_MS = 1500UL;        // 客户端掉线后仍按 100 Hz 发多久
const uint32_t TX_STALL_LOG_US = 20000UL;       // 单次 endPacket 超过 20 ms 记一次
uint32_t tLastSend = 0;
uint32_t tLastStat = 0;
bool csvOn = true;

// ---------------- 工具函数 ----------------
// ADC 抗串扰：同一通道连读 3 次，前两次用于给采样保持电容充电，只取最后一次。
// 摇杆是 10 kΩ 电位器，源阻抗高，单次采样窗口内电容充不满，会把上一通道的电压带进来。
// 连读 3 次相当于给电容多两个采样周期，可显著压低跨通道串扰（代价：单路耗时约×3）。
static inline float readMvStable(uint8_t pin) {
  (void)analogReadMilliVolts(pin);
  (void)analogReadMilliVolts(pin);
  return (float)analogReadMilliVolts(pin);
}

// 按键消抖（对齐方案书 M11：去抖 ≥20 ms）
// 200 Hz 采样 → 连续 4 次（20 ms）读到同一电平才认作稳定态。
// 位置放在采样回调里，不额外占用定时器；stable/cnt 都是静态量，
// 只有采样回调一个写者、loop 只读返回值，无需加锁。
// 注意：微动模块的手感弹跳典型 5—15 ms，不去抖时一次按下会被 200 Hz 采到
// 2—3 帧不同结果，游戏里表现为"一按多下"或"按下没反应"。
#define BTN_DEBOUNCE_N 4
static uint8_t readButtons() {
  static uint8_t stable = 0;  // bit0=A bit1=B bit2=C
  static uint8_t cnt[3] = { 0, 0, 0 };
  const uint8_t pins[3] = { PIN_BTN_A, PIN_BTN_B, PIN_BTN_C };
  for (uint8_t i = 0; i < 3; i++) {
    bool raw = (digitalRead(pins[i]) == LOW);  // 内部上拉，按下接地 = 低有效
    bool curr = ((stable >> i) & 1) != 0;
    if (raw == curr) {
      cnt[i] = 0;  // 与稳定态一致：清计数
    } else if (++cnt[i] >= BTN_DEBOUNCE_N) {
      cnt[i] = 0;
      stable ^= (uint8_t)(1u << i);  // 连续 N 次不同才翻转
    }
  }
  return stable;
}

// ---------------- 极值跟踪（任务书 1(5)：采集零点与极值生成校准曲线） ----------------
// 零点由 c 键现场标定；两端端点由上电以来的实际行程累计得到。
// 用滤波后的 mV（滞后约一个 tau，10 ms 量级）而不是原始值：
// 原始值的毛刺会把端点抬到比真实位置更远，做出来的曲线在端点附近变"软"，
// 玩家表现是"推到底了但速度上不去"。滤波值只要停住 1 s 就收敛到真实端点。
// 一直在跑，不额外占运算；串口 r 键清零重学。
static volatile float g_extLo[4] = { 1e9f, 1e9f, 1e9f, 1e9f };
static volatile float g_extHi[4] = { -1e9f, -1e9f, -1e9f, -1e9f };
static volatile float g_extTrigLo = 1e9f, g_extTrigHi = -1e9f;

// v0.9.50：串口 r 与 App 校准引导（field 10 val=1）共用，清空本次上电累计的极值。
static void clearExtremes() {
  for (int i = 0; i < 4; i++) {
    g_extLo[i] = 1e9f;
    g_extHi[i] = -1e9f;
  }
  g_extTrigLo = 1e9f;
  g_extTrigHi = -1e9f;
}

static void trackExtremes() {
  const float v[4] = { g_filt.x, g_filt.y, g_filt.x2, g_filt.y2 };
  for (int i = 0; i < 4; i++) {
    if (v[i] < g_extLo[i]) g_extLo[i] = v[i];
    if (v[i] > g_extHi[i]) g_extHi[i] = v[i];
  }
  if (g_filt.trig < g_extTrigLo) g_extTrigLo = g_filt.trig;
  if (g_filt.trig > g_extTrigHi) g_extTrigHi = g_filt.trig;
}

// ---------------- v0.9.18：按键响应时延（M11 判据 ≤20 ms） ----------------
// 口径：采样回调里发现 buttons 跳变就记 micros()（采样时刻，物理按下最多比它早 5 ms），
//   该帧 endPacket() 返回后再算差值 —— 得到"按键被采样到 → 报文出队"的耗时。
//   不含空口传输（1 m 实测 RTT/2 约 2—5 ms）与上位机渲染，报告必须写明。
//   一旦有客户端，发送周期 10 ms，故理论最坏 ≈ 5（采样量化）+ 10（等发送）+ 发送耗时 ≈ 15 ms。
static volatile uint32_t g_keyEdgeUs = 0;
static volatile uint8_t g_keyPend = 0;
static volatile uint32_t g_keyN = 0;  // 本统计窗内计到的按键跳变次数
static volatile uint32_t g_keySumUs = 0;
static volatile uint32_t g_keyMaxUs = 0;
static volatile uint32_t g_keyLastUs = 0;
static volatile uint8_t g_keyLog = 0;  // 1 = 逐次打印 # key=（算 P50/P95 用），默认关

// v0.9.57：HID 通道 M11 埋点（与 UDP 侧 g_keyPend 同构）。
//   采样回调里按键跳变时与 g_keyPend 同时打点；HID 独立节拍里 Gamepad.send() 成功返回后结算。
//   口径：去抖后采样时刻 → Gamepad.send() 返回，不含 20 ms 去抖与上游 USB 轮询等待。
static volatile uint32_t g_hkeyEdgeUs = 0;
static volatile uint8_t g_hkeyPend = 0;
static volatile uint32_t g_hkeyN = 0;
static volatile uint32_t g_hkeySumUs = 0;
static volatile uint32_t g_hkeyMaxUs = 0;
static volatile uint32_t g_hkeyLastUs = 0;

// v0.9.22：最后一次被判为"有人在动"的轴值，唤醒时打印出来定位是谁把待机打断的
static volatile int16_t g_actX = 0, g_actY = 0, g_actTrig = 0;
static volatile uint8_t g_actBtn = 0;

// ---------------- 采样回调（esp_timer 任务上下文，非中断） ----------------
// 只做三件事：读 6 路 ADC、滤波映射、写环形缓冲。不打印、不联网、不阻塞。
// v0.9.30：M8 阶跃自测用的环形缓冲（回调里只写不打印，主循环负责吐）
#define STEP_LOG_CAP 512
static volatile uint8_t g_stepMode = 0;
static volatile uint32_t g_stepT0Us = 0;
struct StepRec { uint32_t el_us; int16_t raw; int16_t filt; };
static StepRec g_stepLog[STEP_LOG_CAP];
static volatile uint16_t g_stepWr = 0, g_stepRd = 0;
static volatile uint32_t g_stepDrop = 0;
static bool g_csvBeforeStep = false;   // v0.9.31（D9）：自测前的 CSV 状态，结束时按原值恢复

static void onSampleTimer(void *arg) {
  (void)arg;
  uint32_t now = (uint32_t)micros();

  // 采样间距统计：直接给 M1（5 ms ±0.2 ms）提供实测依据
  if (g_last_us != 0) {
    uint32_t dt = now - g_last_us;
    if (dt < g_dt_min) g_dt_min = dt;
    if (dt > g_dt_max) g_dt_max = dt;
    g_dt_sum += dt;
    g_dt_n++;
  }
  g_last_us = now;

  float raw[6];
  raw[0] = readMvStable(PIN_JOY_X);
  raw[1] = readMvStable(PIN_JOY_Y);
  raw[2] = readMvStable(PIN_JOY2_X);
  raw[3] = readMvStable(PIN_JOY2_Y);
  raw[4] = readMvStable(PIN_TRIGGER);
  raw[5] = readMvStable(PIN_VBAT);

  // v0.9.30：M8 阶跃自测——在滤波之前把 LX 覆盖成理想方波。
  // 只动 raw[0]，其余通道照常，且走的是同一条 EMA → 归一化路径，与预研做法一致。
  if (g_stepMode) {
    uint32_t el = now - g_stepT0Us;
    // v0.9.31（D8）：命令在主循环里置 t0，而采样任务可能已经取了更早的 now，
    // 第一拍相减为负、被当成 uint32 打出 4294966514。超过半周一律当 0 处理，
    // 只影响自测第一行，不影响后面的判据。
    if (el > 0x80000000UL) el = 0;
    raw[0] = (el >= (uint32_t)STEP_UP_MS * 1000UL && el < (uint32_t)STEP_DOWN_MS * 1000UL)
               ? STEP_HI_MV : STEP_LO_MV;
  }

  js_filter_update(&g_filt, raw, g_alpha);

  if (g_stepMode) {
    uint16_t w = g_stepWr;
    if ((uint16_t)(w - g_stepRd) < STEP_LOG_CAP) {
      g_stepLog[w % STEP_LOG_CAP].el_us = now - g_stepT0Us;
      g_stepLog[w % STEP_LOG_CAP].raw   = (int16_t)raw[0];
      g_stepLog[w % STEP_LOG_CAP].filt  = (int16_t)g_filt.x;
      g_stepWr = w + 1;
    } else {
      g_stepDrop++;
    }
  } else {
    trackExtremes();  // 任务书 1(5)：累计各轴实际到过的端点（自测期间不能算，会污染极值）
  }

  // 供电轨判定：分压点 → 轨电压（×VBAT_DIVIDER）；带回差防抖
  float rail = g_filt.vbat * VBAT_DIVIDER;
  g_railMv = rail;
  if (!g_batLow && rail < (float)VBAT_LOW_MV) {
    g_batLow = 1;
  } else if (g_batLow && rail > (float)VBAT_LOW_MV + 100.0f) {
    g_batLow = 0;
  }

  JsAxes ax;
  js_map(&g_filt, &g_cal, &g_cfg, &ax);
  ax.buttons = readButtons();

  // v0.9.18：按键跳变打点（M11）。放在采样回调里，记的是"这一拍看到按键变了"的时刻。
  static uint8_t prevBtn = 0;
  if (ax.buttons != prevBtn) {
    g_keyEdgeUs = now;
    g_keyPend = 1;  // 已在等下一帧把新状态发出去，帧一发出就结算时延
    g_hkeyEdgeUs = now;   // v0.9.57：HID 侧同时打点
    g_hkeyPend = 1;
    prevBtn = ax.buttons;
  }

  // 无操作计时（任务书 1(6)）：任一轴有明显动作或任一按键按下，才算"有人在用"。
  // v0.9.14：判据原来只要 ax 非 0 就算动作，但轴值过死区不等于"有人在动"。
  // v0.9.22（12-12 实测第三次才定稿）：静止时仍会有**单点尖峰**冒充动作。
  //   实测 17:53:49 进待机后，18:05:13 被一次“resumed”打断，15 min 计时清零，
  //   深休眠永远到不了。扳机自己也在慢漂（raw 1656→1886 mV，映射 82—137），偶尔冲过门槛。
  //   改法：要求**连续 3 拍（15 ms）**都超阈值才算动作 —— 尖峰过不去，真推杆一秒两百多拍，
  //   第一拍就记下时间，不会漏。同时记下最后一次超阈值的值，供唤醒时打印定位。
  static uint8_t actCnt = 0;
  bool actNow =
    (ax.buttons != 0) || abs((int)ax.x) >= ACTIVITY_MIN || abs((int)ax.y) >= ACTIVITY_MIN || abs((int)ax.x2) >= ACTIVITY_MIN || abs((int)ax.y2) >= ACTIVITY_MIN || abs((int)ax.trig) >= ACTIVITY_MIN_TRIG;
  if (actNow) {
    if (actCnt < 3) actCnt++;
    g_actX = ax.x;
    g_actY = ax.y;
    g_actTrig = ax.trig;
    g_actBtn = ax.buttons;
  } else {
    actCnt = 0;
  }
  if (actCnt >= 3) {
    g_lastActivityMs = millis();
  }

  uint32_t wr = g_wr;
  if (wr - g_rd >= RING_CAP) {
    g_drop++;  // 主循环跟不上时丢新样本，计数上报
  } else {
    SampleRec *r = &g_ring[wr & (RING_CAP - 1)];
    r->t_us = now;
    r->x = ax.x;
    r->y = ax.y;
    r->x2 = ax.x2;
    r->y2 = ax.y2;
    r->trig = ax.trig;
    r->buttons = ax.buttons;
    float v = g_filt.vbat * VBAT_DIVIDER / 100.0f;
    r->vbat = (uint8_t)(v > 255.0f ? 255.0f : (v < 0.0f ? 0.0f : v));
    for (int i = 0; i < 6; i++) r->raw[i] = raw[i];
    __sync_synchronize();
    g_wr = wr + 1;
  }
  g_hz_count++;
}

// ---------------- 输出模式（任务书 1(3)：双模输出，可切换使用） ----------------
// 任务书原文是「提供游戏控制器与调试数据流两种输出方式，可切换使用」。
// 原实现是两路同时输出，虽然都能用，但①不满足"可切换"②接游戏时 CSV 打印和 Wi-Fi
// 仍在跑，会白白占用 5 ms 周期的余量。这里给三档，串口 m 键循环。
#define OUT_BOTH 0  // 双路同时（默认，调试最方便）
#define OUT_HID 1   // 只出 HID 手柄（接游戏，不跑 UDP/CSV）
#define OUT_UDP 2   // 只出 UDP + CSV（纯调试数据流）
static volatile uint8_t g_outMode = OUT_BOTH;

// ---------------- 心跳帧（任务书 1(4)：心跳维持；方案书 M18 要求 100 ms） ----------------
// 单独一个 16 B 小包，与数据帧同端口，用 magic 0xA6 与数据帧 0xA5 分流。
// 三个作用：证明设备活着；携带链路与电源状态；数据帧停发时上位机仍能判"在线"。
struct __attribute__((packed)) Heartbeat {
  uint8_t magic;       // 0xA6
  uint8_t id;          // 设备号
  uint16_t seq;        // 心跳序号
  uint32_t uptime_ms;  // 上电毫秒
  uint16_t rail_mv;    // 供电轨电压（mV）
  uint8_t bat_low;     // 低电量标志
  uint8_t mode;        // 输出模式 0/1/2
  uint8_t clients;     // AP 在线客户端数
  uint8_t drift;       // 漂移告警（M24）
  uint8_t flags;       // 预留
  uint8_t rsv;         // 预留
};

static Heartbeat hb;
static uint16_t hbSeq = 0;
static volatile uint32_t g_lastLinkMs = 0;    // 上次判定"有客户端"的时刻（判据②兜底用）
static volatile uint32_t g_lastAckMs = 0;     // 最近一次收到上位机 ack 的时刻（判据①）
static volatile uint8_t g_ackSeen = 0;        // 1 = 本局上位机发过 ack，此后以 ack 判链路
static volatile uint32_t g_ackCnt = 0;        // 累计收到的 ack 数，串口统计行用来确认上位机版本
// v0.9.38：手机端（M32）接入。固件原来只会把数据/心跳单播给 HOST_IP，
// 手机拿不到实时帧；这里记住最近发过包的客户端地址，5 s 内有效，
// 数据帧与心跳同时给它补一份（与 HOST_IP 相同则不重复发）。
static IPAddress g_peerIp(0, 0, 0, 0);
static uint16_t g_peerPort = 0;
static uint32_t g_peerMs = 0;
#define PEER_TIMEOUT_MS 5000

static void udpSendTelemetry(const void *p, size_t n);
static void paramReply(IPAddress ip, uint16_t port, uint8_t seq, uint8_t field, uint16_t val, uint8_t result);
static void handleParamReq(const uint8_t *d, int n, IPAddress ip, uint16_t port);
static volatile uint8_t g_linkLost = 0;       // 1 = 断线，数据帧轴值回中
static volatile uint32_t g_lastClientMs = 0;  // 最近一次有客户端在线的时刻（决定发送周期）
static volatile uint32_t g_txStall = 0;       // endPacket 阻塞超过 TX_STALL_LOG_US 的次数
static volatile uint32_t g_txStallMaxUs = 0;  // 最长的一次 endPacket 耗时
static volatile uint32_t g_txCnt = 0;         // 每秒实际发出的数据帧数（M2 判据用，串口自证）

static volatile uint8_t g_driftAlarm = 0;  // M24 漂移告警

// ---------------- v0.9.26：静置自动零点跟踪（缺陷 D1 根治项） ----------------
// 关键设计：把"标定零点"与"跟踪零点"分成两层。
//   g_zeroBase[]  = 按 c/z 标定出来的零点，永不改动 —— 只给漂移检测（M24）当基准用。
//   g_zeroAdjust[]= 本次上电的跟踪补偿量，叠在 base 上得到实际生效的中位。
// 这样做的原因：如果直接改 g_cal 再拿它当漂移基准，M24 的告警会被自己抹平
//   （"漂移"永远测不出来，指标既失真又不可信）。分开之后，输出被补偿、
//   而漂移检测仍能看到"真实漂了多远"，两项互不干扰。
static float g_zeroBase[4] = { 0, 0, 0, 0 };    // lx, ly, rx, ry
static float g_zeroAdjust[4] = { 0, 0, 0, 0 };
static volatile uint8_t g_autoZeroEn = AUTOZERO_EN;

// 把当前 g_cal 中位当作新的标定基准，并清掉跟踪量（按 c/z 之后必须调一次）
static void zeroBaseSnapshot() {
  g_zeroBase[0] = g_cal.off_x;
  g_zeroBase[1] = g_cal.off_y;
  g_zeroBase[2] = g_cal.off_x2;
  g_zeroBase[3] = g_cal.off_y2;
  for (int i = 0; i < 4; i++) g_zeroAdjust[i] = 0.0f;
}

// ---------------- v0.9.16：心跳→ack 往返时间（M12/M13 的延迟口径） ----------------
// 为什么不在 16 B 报文里加时间戳：设备 esp_timer 与 PC 时钟没有共同原点，单程时间戳必须
// 先估 offset 并持续跟踪；而 50 ppm 的晶振偏差跑 10 min 就漂 30 ms，正好是 M12 上限的量级，
// 一次校准的 offset 到测试末尾已经不可用。往返时间不需要时钟同步：发出时刻与收到时刻都在
// 本机取，单向延迟 ≈ RTT/2（假设上下行路径对称）。
// micros() 71 min 回绕，用无符号相减即可，只要 delta < 71 min 就正确。
static volatile uint32_t g_hbSentUs = 0;
static volatile uint8_t g_hbPending = 0;  // 1 = 已发心跳、等 ack
static volatile uint32_t g_rttLastUs = 0;
static volatile uint32_t g_rttMinUs = 0xFFFFFFFFUL;
static volatile uint32_t g_rttMaxUs = 0;
static volatile uint32_t g_rttSumUs = 0;
static volatile uint32_t g_rttN = 0;  // 本统计窗内的样本数
static uint8_t g_rttLog = 0;          // 串口 'l' 开关：逐包打印 # rtt=，用于导出分布算 P50/P95

// ---------------- 参数持久化（任务书 1(7)：断电保存、上电自动加载） ----------------
// 存：四轴中位、扳机中位与两侧跨度、死区、折线参数、输出模式。
// 不存：ADC 基准、滤波时间常数 —— 这些是硬件/算法常量，改了必须重编译，
// 从 NVS 下发反而会造成"板上参数与代码不一致"，是最难查的一类问题。
static Preferences g_nvs;

// v0.9.29：本次上电是否走过"首次开机自动标定"。
// 走过就说明 NVS 原本是空的（新板/刚擦过 Flash），此时不能把这份临时标定推到云端，
// 否则云端那份真档案会被覆盖，换机恢复当场失去恢复源。
static bool g_autoCalThisBoot = false;

// v0.9.6：双份快照 + CRC16 + 写入序号。
// 背景：NVS 库对"掉电时正在写的那条"有保护，但整页被判定 Corrupted 时该页条目会一起
// 不可访问（ESP-IDF nvs_flash 文档 "Corrupted" 节）。自己再叠一层冗余，代价只有 92 B。
#define PARAM_MAGIC 0x44574743UL  // 'DWGC'
#define PARAM_SLOT_A "cfgA"
#define PARAM_SLOT_B "cfgB"
#define PARAM_RAIL_MIN_WRITE_MV 3000.0f  // 低于 3.0 V 拒写

typedef struct __attribute__((packed)) {
  uint32_t magic;
  uint16_t ver;
  uint16_t crc;                          // 覆盖 crc 之后的全部字节
  uint32_t seq;                          // 写入序号，越大越新
  float cx, cy, cx2, cy2, tc, tsp, tsn;  // 四轴中位 + 扳机中位与两侧跨度
  float dz, tdead, knee, gain;           // 死区与折线
  float lo[4], hi[4];                    // 四轴实测极值
  uint8_t mode;
  uint8_t pad[3];
} ParamBlob;

static uint16_t crc16_ccitt(const uint8_t *p, size_t n) {
  uint16_t c = 0xFFFF;
  while (n--) {
    c ^= (uint16_t)(*p++) << 8;
    for (uint8_t i = 0; i < 8; i++)
      c = (c & 0x8000) ? (uint16_t)((c << 1) ^ 0x1021) : (uint16_t)(c << 1);
  }
  return c;
}

// 注意：这三个函数的形参一律用 void*，不用 ParamBlob&。
// Arduino 的构建流程会把函数原型自动插到文件前部（实测插在 include 之后、本结构体之前），
// 原型里若出现 ParamBlob 就会"未声明"。用 void* 把类型信息留在函数体内，即可绕开。
static uint16_t blobCrc(const void *raw) {
  const ParamBlob *b = (const ParamBlob *)raw;
  const uint8_t *p = (const uint8_t *)b + offsetof(ParamBlob, seq);
  return crc16_ccitt(p, sizeof(ParamBlob) - offsetof(ParamBlob, seq));
}

static void fillBlob(void *raw) {
  ParamBlob &b = *(ParamBlob *)raw;
  memset(&b, 0, sizeof(b));
  b.magic = PARAM_MAGIC;
  b.ver = PARAM_VERSION;
  // v0.9.31（D10）：中位取"标定基准"(g_zeroBase)，不再取含本次上电自动零点跟踪量
  // 的 g_cal.off_*。改前 12-15 同一块板连按两次 E 得到 486E / 0963 两个 crc，
  // 云端快照不可复现；跟踪量本来就是每次上电重新收敛的临时补偿，不该进快照。
  b.cx = g_zeroBase[0];
  b.cy = g_zeroBase[1];
  b.cx2 = g_zeroBase[2];
  b.cy2 = g_zeroBase[3];
  b.tc = g_cal.trig_center_mv;
  b.tsp = g_cal.trig_span_pos_mv;
  b.tsn = g_cal.trig_span_neg_mv;
  b.dz = g_cfg.joy_deadzone_mv;
  b.tdead = g_cfg.trig_dead_mv;
  b.knee = g_cfg.curve_knee_norm;
  b.gain = g_cfg.curve_low_gain;
  for (int i = 0; i < 4; i++) {
    b.lo[i] = g_cfg.ax_min_mv[i];
    b.hi[i] = g_cfg.ax_max_mv[i];
  }
  b.mode = g_outMode;
}

// v0.9.15：标定合理性校验。
// 2026-12-10 踩过一次真实事故：摇杆/扳机悬空时 ADC 五路同时读满（3135 mV），
// 此时按 z 会把"悬空满值"当成中位存进 NVS，重启后整机标定全废、推杆没反应。
// 3V3 供电下真实中位只可能落在 0.2—2.95 V 之间，落在外面一律判为无效。
#define CAL_SANE_LO 200.0f
#define CAL_SANE_HI 2950.0f
static bool calSane(const void *raw) {
  const ParamBlob &v = *(const ParamBlob *)raw;
  const float c[5] = { v.cx, v.cy, v.cx2, v.cy2, v.tc };
  for (int i = 0; i < 5; i++) {
    if (c[i] < CAL_SANE_LO || c[i] > CAL_SANE_HI) return false;
  }
  if (v.tsp < 50.0f || v.tsn < 50.0f) return false;  // 扳机两侧行程不可能这么小
  // v0.9.56：这里仍按宽口径 10—400 mV 做存储合理性判断（兼容 v0.9.55 前写入的旧档），
  // 可调范围 29—145 mV（DEADZONE_MIN_MV/MAX_MV）在 applyBlob 读入时钳制；
  // 不在 calSane 里收窄，否则旧档会被整份拒读、连标定一起作废。
  if (v.dz < 10.0f || v.dz > 400.0f) return false;   // 摇杆死区存储合理性 10—400 mV
  return true;
}

// 五路中位是否落在合理区间：c / z 赋值前先过这一关。
// 悬空时五路会同时读到 3135 mV，一旦赋给 g_cal 就当场把在跑的标定弄废
// （NVS 那边虽然会拒写，但 RAM 里的值已经脏了，必须重启才能恢复）。
static bool centersOk(float lx, float ly, float rx, float ry, float t) {
  const float a[5] = { lx, ly, rx, ry, t };
  for (int i = 0; i < 5; i++) {
    if (a[i] < CAL_SANE_LO || a[i] > CAL_SANE_HI) return false;
  }
  return true;
}

// 读一份快照；magic/版本/CRC/合理性任一不符即视为无效
static bool readSlot(const char *key, void *outRaw) {
  ParamBlob &out = *(ParamBlob *)outRaw;
  if (!g_nvs.begin(NVS_NAMESPACE, true)) return false;
  size_t len = g_nvs.getBytesLength(key);
  bool got = (len == sizeof(ParamBlob)) && (g_nvs.getBytes(key, &out, sizeof(ParamBlob)) == sizeof(ParamBlob));
  g_nvs.end();
  if (!got) return false;
  if (out.magic != PARAM_MAGIC || out.ver != PARAM_VERSION) return false;
  if (blobCrc(&out) != out.crc) return false;
  if (!calSane(&out)) {
    Serial.printf("# nvs: slot %s failed sanity check, ignored\r\n", key);
    return false;
  }
  return true;
}

static void saveParams() {
  // 弱电保护：轨电压偏低时宁可不保存，也不写坏
  if (g_railMv > 500.0f && g_railMv < PARAM_RAIL_MIN_WRITE_MV) {
    Serial.printf("# nvs: rail=%.2f V < %.2f V, refuse to write\r\n",
                  g_railMv / 1000.0f, PARAM_RAIL_MIN_WRITE_MV / 1000.0f);
    return;
  }

  // 覆盖"较旧"的那一份，保证任何时刻至少有一份是完整的
  ParamBlob a, b;
  uint32_t sA = readSlot(PARAM_SLOT_A, &a) ? a.seq : 0;
  uint32_t sB = readSlot(PARAM_SLOT_B, &b) ? b.seq : 0;
  const char *key = (sA <= sB) ? PARAM_SLOT_A : PARAM_SLOT_B;

  ParamBlob out;
  fillBlob(&out);
  // v0.9.15：写得进也要写得住。中位明显不合理（悬空、断线、按着杆标定）时直接拒写，
  // 免得一次误操作把两份槽都覆盖成废数据、重启后才发现在也回不去。
  if (!calSane(&out)) {
    Serial.printf("# nvs: center implausible (L=%.0f/%.0f R=%.0f/%.0f T=%.0f), refuse to write\r\n",
                  out.cx, out.cy, out.cx2, out.cy2, out.tc);
    return;
  }
  out.seq = (sA > sB ? sA : sB) + 1;
  out.crc = blobCrc(&out);

  if (!g_nvs.begin(NVS_NAMESPACE, false)) {
    Serial.println("# nvs: open for write failed");
    return;
  }
  size_t w = g_nvs.putBytes(key, &out, sizeof(out));
  g_nvs.end();

  if (w == sizeof(out))
    Serial.printf("# nvs: saved %s seq=%lu crc=%04X\r\n", key, (unsigned long)out.seq, out.crc);
  else
    Serial.printf("# nvs: WRITE FAILED %s (%u/%u bytes)\r\n",
                  key, (unsigned)w, (unsigned)sizeof(out));
}

// 把一份档案灌进运行时。loadParams()（上电）与档案切换（串口 1..4）走同一条路，
// 免得"上电能生效、切换不生效"这类两套代码的经典分歧。
// persist=true 时才允许在抬扳机死区后回写 NVS；切换档案时由调用方统一写一次。
// 形参必须写成 void*，不能写 const ParamBlob&：Arduino 会把所有函数原型插到文件最前面，
// 那时 ParamBlob 还没声明，编译器当场报 "'ParamBlob' does not name a type"（本文件 637 行
// 记的同一个坑）。类型信息留在函数体内做一次转换即可。
static void applyBlob(const void *raw, bool persist) {
  const ParamBlob &v = *(const ParamBlob *)raw;
  g_cal.off_x = v.cx;
  g_cal.off_y = v.cy;
  g_cal.off_x2 = v.cx2;
  g_cal.off_y2 = v.cy2;
  g_cal.trig_center_mv = v.tc;
  g_cal.trig_span_pos_mv = v.tsp;
  g_cal.trig_span_neg_mv = v.tsn;
  // v0.9.40：旧档里可能存着被「误按 c」写坏的扳机跨度（几十到几百 mV），
  //   读进来若不在 [0.9×标称, 2×标称] 就回退标称并回写，免得四套档案切一次中一次。
  bool trigSpanBad = (g_cal.trig_span_pos_mv < TRIG_SPAN_MIN_MV || g_cal.trig_span_pos_mv > TRIG_SPAN_MAX_MV ||
                      g_cal.trig_span_neg_mv < TRIG_SPAN_MIN_MV || g_cal.trig_span_neg_mv > TRIG_SPAN_MAX_MV);
  if (trigSpanBad) {
    Serial.printf("# nvs: trig span %.0f/%.0f mV implausible -> nominal %.0f/%.0f\r\n",
                  g_cal.trig_span_pos_mv, g_cal.trig_span_neg_mv,
                  (double)TRIGGER_SPAN_MV, (double)TRIGGER_SPAN_NEG_MV);
    g_cal.trig_span_pos_mv = (float)TRIGGER_SPAN_MV;
    g_cal.trig_span_neg_mv = (float)TRIGGER_SPAN_NEG_MV;
    if (persist) saveParams();
  }
  g_cfg.joy_deadzone_mv = v.dz;
  // v0.9.56（P0-4）：旧档/云端档案里可能存着越界死区（v0.9.55 前 0xA8 收 10—400 mV），
  //   读进来先钳到 DEADZONE_MIN_MV—MAX_MV，再照常回写，免得切一次档案手感就变一次。
  if (g_cfg.joy_deadzone_mv < (float)DEADZONE_MIN_MV || g_cfg.joy_deadzone_mv > (float)DEADZONE_MAX_MV) {
    const float dzOld = g_cfg.joy_deadzone_mv;
    g_cfg.joy_deadzone_mv = (dzOld < (float)DEADZONE_MIN_MV) ? (float)DEADZONE_MIN_MV : (float)DEADZONE_MAX_MV;
    Serial.printf("# nvs: deadzone %.0f mV out of %d-%d, clamped to %.0f mV\r\n",
                  dzOld, DEADZONE_MIN_MV, DEADZONE_MAX_MV, g_cfg.joy_deadzone_mv);
    if (persist) saveParams();
  }
  g_cfg.trig_dead_mv = v.tdead;
  // v0.9.26：扳机死区在 NVS 里存着旧值（25 mV），直接赋值会把新编的 70 mV 覆盖掉，
  //   "改了宏却没生效"就是这么来的。这里加一道硬下限：低于 TRIGGER_DEAD_MV 一律抬到
  //   编译值并回写，保证"宏改了板上就一定是这个数"。
  if (g_cfg.trig_dead_mv < (float)TRIGGER_DEAD_MV) {
    g_cfg.trig_dead_mv = (float)TRIGGER_DEAD_MV;
    Serial.printf("# nvs: trig dead %.0f -> %.0f mV (raised to compile-time floor)\r\n",
                  (double)v.tdead, (double)g_cfg.trig_dead_mv);
    if (persist) saveParams();
  }
  g_cfg.curve_knee_norm = v.knee;
  g_cfg.curve_low_gain = v.gain;
  g_outMode = v.mode;
  for (int i = 0; i < 4; i++) {
    g_cfg.ax_min_mv[i] = v.lo[i];
    g_cfg.ax_max_mv[i] = v.hi[i];
  }
}

// 返回 true 表示成功读到有效参数
static bool loadParams() {
  ParamBlob a, b;
  bool va = readSlot(PARAM_SLOT_A, &a);
  bool vb = readSlot(PARAM_SLOT_B, &b);
  if (!va && !vb) {
    Serial.println("# nvs: no valid param blob, using compile-time defaults");
    return false;
  }
  bool useA = va && (!vb || a.seq >= b.seq);
  const ParamBlob &v = useA ? a : b;

  applyBlob(&v, true);

  if (va != vb)
    Serial.printf("# nvs: one slot invalid (A=%d B=%d), used %s\r\n",
                  (int)va, (int)vb, useA ? PARAM_SLOT_A : PARAM_SLOT_B);
  Serial.printf("# nvs: stored params loaded (%s seq=%lu) t=%lu ms\r\n",
                useA ? PARAM_SLOT_A : PARAM_SLOT_B, (unsigned long)v.seq, (unsigned long)millis());
  return true;
}

// ---------------- 四套参数档案（可行性报告 §2.3.3「NVS 四套档案」） ----------------
// 分工：A/B 两槽仍是"当前生效参数"的掉电副本，M33 的云端整包托管只认它；
//       p1..p4 是四套命名档案。切换只动"当前"，不碰另外三套，
//       所以"赛车用一套、飞行用一套、借人用一套"互不污染。
static uint8_t g_profIdx = 1;

// v0.9.33：「当前生效档案」到底是哪一套——0 = 未归档（空板自动标定 / 云端恢复的临时档案），
// 1..4 = 来自第 N 套命名档案。和 g_profIdx 分开存：g_profIdx 是 `W` 的落点是 1..4，
// 不能让 0 混进去，否则按 W 会报 "index 0 out of range"。
static uint8_t g_profType = 0;

static const char *profileName(uint8_t n) {
  switch (n) {
    case 1: return "竞速";
    case 2: return "精准";
    case 3: return "格斗";
    case 4: return "自定义";
    default: return "未归档";
  }
}

// 云端 cfg_type 属性用的字符串："p1-竞速" … "p4-自定义" / "未归档"
static const char *cfgTypeStr() {
  static char s[24];
  if (g_profType >= 1 && g_profType <= PROFILE_N)
    snprintf(s, sizeof(s), "p%u-%s", (unsigned)g_profType, profileName(g_profType));
  else
    snprintf(s, sizeof(s), "未归档");
  return s;
}

static void profileTypeStore(uint8_t t) {
  if (!g_nvs.begin(NVS_NAMESPACE, false)) return;
  g_nvs.putUChar(PROFILE_KEY_TYPE, t);
  g_nvs.end();
}

static void profileTypeRestore() {
  if (!g_nvs.begin(NVS_NAMESPACE, true)) return;
  uint8_t t = g_nvs.getUChar(PROFILE_KEY_TYPE, 0);
  g_nvs.end();
  g_profType = (t <= PROFILE_N) ? t : 0;
}

static const char *profileKey(uint8_t n) {
  static char k[4];
  snprintf(k, sizeof(k), "p%u", (unsigned)n);
  return k;
}

static void profileStoreIdx(uint8_t n) {
  if (!g_nvs.begin(NVS_NAMESPACE, false)) return;
  g_nvs.putUChar(PROFILE_KEY_IDX, n);
  g_nvs.end();
}

// 上电只读"上次用第几套"这个号码，参数本身仍由 loadParams() 的 A/B 负责，
// 这样即使 p1..p4 全被擦掉，开机也一定能用。
static void profileRestoreIdx() {
  if (!g_nvs.begin(NVS_NAMESPACE, true)) return;
  uint8_t n = g_nvs.getUChar(PROFILE_KEY_IDX, 1);
  g_nvs.end();
  g_profIdx = (n >= 1 && n <= PROFILE_N) ? n : 1;
}

// 把当前参数存进第 N 套
static bool profileSave(uint8_t n) {
  if (n < 1 || n > PROFILE_N) {
    Serial.printf("# prof: index %u out of range 1..%d\r\n", (unsigned)n, PROFILE_N);
    return false;
  }
  ParamBlob out;
  fillBlob(&out);
  if (!calSane(&out)) {
    Serial.printf("# prof: slot %u not saved (center implausible)\r\n", (unsigned)n);
    return false;
  }
  ParamBlob old;
  uint32_t s = readSlot(profileKey(n), &old) ? old.seq : 0;
  out.seq = s + 1;
  out.crc = blobCrc(&out);

  if (!g_nvs.begin(NVS_NAMESPACE, false)) {
    Serial.println("# prof: nvs open for write failed");
    return false;
  }
  size_t w = g_nvs.putBytes(profileKey(n), &out, sizeof(out));
  g_nvs.end();
  if (w != sizeof(out)) {
    Serial.printf("# prof: WRITE FAILED p%u (%u/%u)\r\n", (unsigned)n, (unsigned)w, (unsigned)sizeof(out));
    return false;
  }
  Serial.printf("# prof: saved to slot %u seq=%lu\r\n", (unsigned)n, (unsigned long)out.seq);
  g_profType = n;          // v0.9.33：存进哪套，当前生效档案就算哪套
  profileTypeStore(n);
  return true;
}

// 切到第 N 套：读档案 → 灌运行时 → 同步成 A/B 的当前值 → 记住号码
static bool profileLoad(uint8_t n) {
  if (n < 1 || n > PROFILE_N) {
    Serial.printf("# prof: index %u out of range 1..%d\r\n", (unsigned)n, PROFILE_N);
    return false;
  }
  ParamBlob b;
  if (!readSlot(profileKey(n), &b)) {
    // v0.9.34 修设计缺陷：原来空槽直接拒绝、不动 g_profIdx，而 W 只往 g_profIdx 存，
    // 于是 p2..p4 永远没有入口——四套等于只能存一套。现在空槽改成"设为目标套"：
    // 参数保持不动，只把落点挪过去，接着按 W 就能把当前参数存进这一套。
    g_profIdx = n;
    profileStoreIdx(n);
    Serial.printf("# prof: slot %u empty — 已设为目标套，参数未改动；按 W 把当前参数存入 p%u\r\n",
                  (unsigned)n, (unsigned)n);
    return false;
  }
  applyBlob(&b, false);
  g_profIdx = n;
  g_profType = n;        // v0.9.33：当前生效档案 = 第 N 套
  saveParams();          // 当前值落成 A/B，云端托管跟着换
  profileStoreIdx(n);
  profileTypeStore(n);
  Serial.printf("# prof: switched to %u (seq=%lu crc=%04X) dz=%.0f knee=%.2f mode=%d\r\n",
                (unsigned)n, (unsigned long)b.seq, b.crc,
                (double)g_cfg.joy_deadzone_mv, (double)g_cfg.curve_knee_norm, (int)g_outMode);
  return true;
}

// ---------------- 手机端整包档案传输（v0.9.50，供 App 本地 JSON 备份/恢复） ----------------
// 请求：AB seq op slot len [payload...]     op 1=读槽，2=写槽；slot=1..4（p1..p4）
// 应答：AC seq op slot status len [payload...]   status 0=OK 1=包/CRC/版本不符 2=合理性失败
//                                               3=空槽 4=NVS 写失败 5=槽号越界
// 写槽只更新 pN 备份槽（不切换当前运行参数、不改 g_profType）；App 恢复后再用 field=4 切回原档案。
static void cfgXferReply(IPAddress ip, uint16_t port, uint8_t seq, uint8_t op, uint8_t slot,
                         uint8_t status, const uint8_t *payload, uint8_t len) {
  uint8_t r[6 + sizeof(ParamBlob)];
  r[0] = CFG_XFER_RSP_MAGIC;
  r[1] = seq;
  r[2] = op;
  r[3] = slot;
  r[4] = status;
  r[5] = len;
  if (len > 0 && payload) memcpy(r + 6, payload, len);
  udp.beginPacket(ip, port);
  udp.write(r, (size_t)6 + len);
  udp.endPacket();
}

static void handleCfgXfer(const uint8_t *d, int n, IPAddress ip, uint16_t port) {
  if (n < 5) return;
  const uint8_t seq = d[1];
  const uint8_t op = d[2];
  const uint8_t slot = d[3];
  const uint8_t len = d[4];

  if (slot < 1 || slot > PROFILE_N) {
    cfgXferReply(ip, port, seq, op, slot, 5, NULL, 0);
    Serial.printf("# app: cfg %s slot=%u -> res=5\r\n", op == 1 ? "get" : "put", (unsigned)slot);
    return;
  }

  if (op == 1) {
    ParamBlob b;
    if (!readSlot(profileKey(slot), &b)) {
      cfgXferReply(ip, port, seq, op, slot, 3, NULL, 0);
      Serial.printf("# app: cfg get p%u -> empty\r\n", (unsigned)slot);
      return;
    }
    cfgXferReply(ip, port, seq, op, slot, 0, (const uint8_t *)&b, (uint8_t)sizeof(b));
    Serial.printf("# app: cfg get p%u seq=%lu crc=%04X (%u B)\r\n",
                  (unsigned)slot, (unsigned long)b.seq, b.crc, (unsigned)sizeof(b));
    return;
  }

  if (op == 2) {
    ParamBlob b;
    if (len != (uint8_t)sizeof(ParamBlob) || n < 5 + (int)len) {
      cfgXferReply(ip, port, seq, op, slot, 1, NULL, 0);
      Serial.printf("# app: cfg put p%u rejected (len=%u)\r\n", (unsigned)slot, (unsigned)len);
      return;
    }
    memcpy(&b, d + 5, sizeof(b));
    if (b.magic != PARAM_MAGIC || b.ver != PARAM_VERSION || blobCrc(&b) != b.crc) {
      cfgXferReply(ip, port, seq, op, slot, 1, NULL, 0);
      Serial.printf("# app: cfg put p%u rejected (magic/ver/crc)\r\n", (unsigned)slot);
      return;
    }
    if (!calSane(&b)) {
      cfgXferReply(ip, port, seq, op, slot, 2, NULL, 0);
      Serial.printf("# app: cfg put p%u rejected (sanity)\r\n", (unsigned)slot);
      return;
    }
    ParamBlob old;
    uint32_t s = readSlot(profileKey(slot), &old) ? old.seq : 0;
    b.seq = s + 1;
    b.crc = blobCrc(&b);
    bool ok = false;
    if (g_nvs.begin(NVS_NAMESPACE, false)) {
      size_t w = g_nvs.putBytes(profileKey(slot), &b, sizeof(b));
      g_nvs.end();
      ok = (w == sizeof(b));
    }
    if (ok) {
      cfgXferReply(ip, port, seq, op, slot, 0, NULL, 0);
      Serial.printf("# app: cfg put p%u stored seq=%lu crc=%04X\r\n",
                    (unsigned)slot, (unsigned long)b.seq, b.crc);
    } else {
      cfgXferReply(ip, port, seq, op, slot, 4, NULL, 0);
      Serial.printf("# app: cfg put p%u nvs write failed\r\n", (unsigned)slot);
    }
    return;
  }

  cfgXferReply(ip, port, seq, op, slot, 1, NULL, 0);
}

// ---------------- 按键映射与宏（v0.9.54，上位机 0xAD/0xAE 下发；任务书 2(2)） ----------------
// 逻辑键位 8 bit 与上位机 kLogicalNames 一一对应：bit0=A 1=B 2=C 3=X 4=Y 5=LB 6=RB 7=START。
// 终端只在 HID 手柄输出上应用映射/宏；UDP 调试流的 buttons 仍上送物理 A/B/C 原始位，
// 这样 16 B 报文、手机端与上位机的物理按键显示都不用改。
// 注：函数形参一律 void*，避开 Arduino 自动原型插在结构体定义之前的坑（同 ParamBlob）。
typedef struct __attribute__((packed)) {
  uint8_t mask;    // 该步输出的逻辑键位掩码（0 = 只等待，如 WAIT 步）
  uint8_t dur10;   // 持续时长，单位 10 ms（1..250 → 10..2500 ms；0 表示空步/结束）
} KmStep;

typedef struct __attribute__((packed)) {
  uint16_t magic;                        // KM_BLOB_MAGIC
  uint8_t  ver;                          // KM_BLOB_VER
  uint8_t  nmacro;                       // 0..KM_MACRO_MAX
  uint8_t  map[3];                       // 物理 A/B/C → 0..7 逻辑键 / KM_MAP_NONE / KM_MAP_MACRO|idx
  uint8_t  pad;
  KmStep   steps[KM_MACRO_MAX][KM_STEP_MAX];
  uint16_t crc;                          // crc16_ccitt，覆盖 crc 之前的全部字节
} KeyMapBlob;

#define KM_BLOB_MAGIC 0x4B4Du
#define KM_BLOB_VER   1

static KeyMapBlob g_keymap;
static uint8_t  g_kmLastPhys = 0;                 // 上一拍物理键位（上升沿判据）
static uint8_t  g_kmMacroRun = 0;                 // bit i = 宏 i 正在运行
static uint32_t g_kmMacroStart[KM_MACRO_MAX] = {0, 0, 0, 0};

static void kmSetDefault(void) {
  memset(&g_keymap, 0, sizeof(g_keymap));
  g_keymap.magic = KM_BLOB_MAGIC;
  g_keymap.ver = KM_BLOB_VER;
  g_keymap.map[0] = 0;   // A → 逻辑 A
  g_keymap.map[1] = 1;   // B → 逻辑 B
  g_keymap.map[2] = 2;   // C → 逻辑 C
  g_keymap.nmacro = 0;
  g_keymap.crc = crc16_ccitt((const uint8_t *)&g_keymap, offsetof(KeyMapBlob, crc));
}

static uint16_t kmCrc(const void *raw) {
  const KeyMapBlob *k = (const KeyMapBlob *)raw;
  return crc16_ccitt((const uint8_t *)k, offsetof(KeyMapBlob, crc));
}

// 返回 0=合法；2=魔数/版本不符；4=内容非法（映射码/宏下标/步数/时长越界）
static uint8_t kmValidate(const void *raw) {
  const KeyMapBlob *k = (const KeyMapBlob *)raw;
  if (k->magic != KM_BLOB_MAGIC || k->ver != KM_BLOB_VER) return 2;
  if (k->nmacro > KM_MACRO_MAX) return 4;
  for (int i = 0; i < 3; i++) {
    const uint8_t m = k->map[i];
    if (m == KM_MAP_NONE) continue;
    if (m & KM_MAP_MACRO) {
      if ((m & 0x0F) >= k->nmacro) return 4;
    } else if (m > 7) {
      return 4;
    }
  }
  for (int m = 0; m < k->nmacro; m++) {
    bool any = false, ended = false;
    for (int s = 0; s < KM_STEP_MAX; s++) {
      const KmStep &st = k->steps[m][s];
      if (st.dur10 == 0) { ended = true; continue; }
      if (ended) return 4;            // 空步之后不许再出现有效步（必须从 0 连续排）
      if (st.dur10 > 250) return 4;   // 单步 >2500 ms 不接受
      any = true;
    }
    if (!any) return 4;               // 空宏不接受
  }
  return 0;
}

static void kmLoad(void) {
  kmSetDefault();
  if (!g_nvs.begin(NVS_NAMESPACE, true)) return;
  KeyMapBlob tmp;
  size_t len = g_nvs.getBytesLength(KEYMAP_NVS_KEY);
  bool got = (len == sizeof(tmp)) && (g_nvs.getBytes(KEYMAP_NVS_KEY, &tmp, sizeof(tmp)) == sizeof(tmp));
  g_nvs.end();
  if (!got) {
    Serial.println("# keymap: none in nvs, identity map (A->A B->B C->C)");
    return;
  }
  if (kmValidate(&tmp) != 0 || kmCrc(&tmp) != tmp.crc) {
    Serial.println("# keymap: nvs blob invalid, fall back to identity map");
    return;
  }
  g_keymap = tmp;
  Serial.printf("# keymap: loaded from nvs nmacro=%u map=%u/%u/%u\r\n",
                (unsigned)g_keymap.nmacro, (unsigned)g_keymap.map[0],
                (unsigned)g_keymap.map[1], (unsigned)g_keymap.map[2]);
}

// 逻辑键位（8 bit）→ HID 报告按钮位。位序按内置 USBHIDGamepad 描述符：
// A=0 B=1 C=2 X=3 Y=4 TL(LB)=6 TR(RB)=7 START=11。
static uint32_t kmLogicalToHid(uint8_t mask) {
  uint32_t bits = 0;
  if (mask & 0x01) bits |= (1UL << 0);    // A
  if (mask & 0x02) bits |= (1UL << 1);    // B
  if (mask & 0x04) bits |= (1UL << 2);    // C
  if (mask & 0x08) bits |= (1UL << 3);    // X
  if (mask & 0x10) bits |= (1UL << 4);    // Y
  if (mask & 0x20) bits |= (1UL << 6);    // LB → TL
  if (mask & 0x40) bits |= (1UL << 7);    // RB → TR
  if (mask & 0x80) bits |= (1UL << 11);   // START
  return bits;
}

// 物理键位 phys（bit0..2）+ 当前毫秒时刻 → 本次 HID 报告的 32 bit 按钮掩码（含宏推进）。
static uint32_t kmApplyHid(uint8_t phys, uint32_t nowMs) {
  const uint8_t cur = phys & 0x07;
  const uint8_t rising = cur & (uint8_t)~g_kmLastPhys;
  g_kmLastPhys = cur;
  for (int i = 0; i < 3; i++) {
    if (!(rising & (1u << i))) continue;
    const uint8_t m = g_keymap.map[i];
    if (m == KM_MAP_NONE || !(m & KM_MAP_MACRO)) continue;
    const uint8_t idx = m & 0x0F;
    if (idx < g_keymap.nmacro) {
      g_kmMacroStart[idx] = nowMs;
      g_kmMacroRun |= (uint8_t)(1u << idx);
      Serial.printf("# km: macro %u start (phys %c)\r\n", (unsigned)idx, (char)('A' + i));
    }
  }
  uint32_t bits = 0;
  for (int i = 0; i < 3; i++) {
    if (!(cur & (1u << i))) continue;
    const uint8_t m = g_keymap.map[i];
    if (m == KM_MAP_NONE || (m & KM_MAP_MACRO)) continue;
    bits |= kmLogicalToHid((uint8_t)(1u << m));
  }
  for (int idx = 0; idx < KM_MACRO_MAX; idx++) {
    if (!(g_kmMacroRun & (1u << idx))) continue;
    const uint32_t el = nowMs - g_kmMacroStart[idx];
    uint32_t acc = 0;
    bool inStep = false;
    for (int s = 0; s < KM_STEP_MAX; s++) {
      const KmStep &st = g_keymap.steps[idx][s];
      if (st.dur10 == 0) break;
      acc += (uint32_t)st.dur10 * 10u;
      if (el < acc) { bits |= kmLogicalToHid(st.mask); inStep = true; break; }
    }
    if (!inStep) {
      g_kmMacroRun &= (uint8_t)~(1u << idx);
      Serial.printf("# km: macro %u done\r\n", (unsigned)idx);
    }
  }
  return bits;
}

// 请求：AD cmd seq [KeyMapBlob]      cmd 0=读回 1=写
// 应答：AE cmd seq result [KeyMapBlob]  result 0=OK 1=命令/长度错 2=魔数/版本错 3=CRC错 4=内容非法 5=NVS写失败
// 任何应答都回带当前生效的 blob，上位机可据此确认终端状态。
static void kmReply(IPAddress ip, uint16_t port, uint8_t cmd, uint8_t seq, uint8_t res, const void *raw) {
  uint8_t r[4 + sizeof(KeyMapBlob)];
  r[0] = KEYMAP_RSP_MAGIC;
  r[1] = cmd;
  r[2] = seq;
  r[3] = res;
  memcpy(r + 4, raw, sizeof(KeyMapBlob));
  udp.beginPacket(ip, port);
  udp.write(r, sizeof(r));
  udp.endPacket();
}

static void handleKeyMap(const uint8_t *d, int n, IPAddress ip, uint16_t port) {
  if (n < 3) return;
  const uint8_t cmd = d[1];
  const uint8_t seq = d[2];
  if (cmd == 0) {
    kmReply(ip, port, cmd, seq, 0, &g_keymap);
    Serial.printf("# keymap: get -> nmacro=%u map=%u/%u/%u\r\n",
                  (unsigned)g_keymap.nmacro, (unsigned)g_keymap.map[0],
                  (unsigned)g_keymap.map[1], (unsigned)g_keymap.map[2]);
    return;
  }
  if (cmd != 1) {
    kmReply(ip, port, cmd, seq, 1, &g_keymap);
    return;
  }
  if (n < 3 + (int)sizeof(KeyMapBlob)) {
    kmReply(ip, port, cmd, seq, 1, &g_keymap);
    Serial.printf("# keymap: put rejected (len=%d need %u)\r\n", n, (unsigned)(3 + sizeof(KeyMapBlob)));
    return;
  }
  KeyMapBlob k;
  memcpy(&k, d + 3, sizeof(k));
  uint8_t res = kmValidate(&k);
  if (res == 0 && kmCrc(&k) != k.crc) res = 3;
  if (res != 0) {
    kmReply(ip, port, cmd, seq, res, &g_keymap);
    Serial.printf("# keymap: put rejected (res=%u)\r\n", (unsigned)res);
    return;
  }
  k.crc = kmCrc(&k);
  bool ok = false;
  if (g_nvs.begin(NVS_NAMESPACE, false)) {
    size_t w = g_nvs.putBytes(KEYMAP_NVS_KEY, &k, sizeof(k));
    g_nvs.end();
    ok = (w == sizeof(k));
  }
  if (!ok) {
    kmReply(ip, port, cmd, seq, 5, &g_keymap);
    Serial.println("# keymap: nvs write failed");
    return;
  }
  g_keymap = k;
  g_kmMacroRun = 0;
  g_kmLastPhys = 0;
  kmReply(ip, port, cmd, seq, 0, &g_keymap);
  Serial.printf("# keymap: stored nmacro=%u map=%u/%u/%u\r\n",
                (unsigned)g_keymap.nmacro, (unsigned)g_keymap.map[0],
                (unsigned)g_keymap.map[1], (unsigned)g_keymap.map[2]);
}

// ---------------- 手机端参数协议（v0.9.38，M32；v0.9.50 扩展校准/原始值） ----------------
// 0xA8 请求 / 0xA9 应答，都是 8 B 定长：
//   A8: magic seq cmd field valL valH rsv rsv   cmd 0=读 1=写
//   A9: magic seq field valL valH result rsv rsv
// result: 0=OK 1=字段不存在 2=值越界 3=档案为空 4=校准被拒/暂无采样
// 字段：1=摇杆死区mV 2=输出模式 3=供电轨mV 4=当前档案 6=固件版本号(9*100+50)
//      10=校准命令(写: 1 清极值、2 一键校准、3 只重取中位；读回最近一次状态 0/4)
//      11..15=实时原始值 mV：LX/LY/RX/RY/TRIG（只读）
static uint8_t runCalibFromLatest(bool withExtremes);

static void udpSendTelemetry(const void *p, size_t n) {
  udp.beginPacket(HOST_IP, UDP_PORT);
  udp.write((const uint8_t *)p, n);
  udp.endPacket();

  if (g_peerPort != 0 && (uint32_t)(millis() - g_peerMs) < PEER_TIMEOUT_MS) {
    IPAddress host;
    host.fromString(HOST_IP);
    if (!(g_peerIp == host && g_peerPort == UDP_PORT)) {
      udp.beginPacket(g_peerIp, g_peerPort);
      udp.write((const uint8_t *)p, n);
      udp.endPacket();
    }
  }
}

static void paramReply(IPAddress ip, uint16_t port, uint8_t seq, uint8_t field, uint16_t val, uint8_t result) {
  uint8_t r[8];
  r[0] = PARAM_RSP_MAGIC;
  r[1] = seq;
  r[2] = field;
  r[3] = (uint8_t)(val & 0xFF);
  r[4] = (uint8_t)(val >> 8);
  r[5] = result;
  r[6] = 0;
  r[7] = 0;
  udp.beginPacket(ip, port);
  udp.write(r, sizeof(r));
  udp.endPacket();
}

static void handleParamReq(const uint8_t *d, int n, IPAddress ip, uint16_t port) {
  if (n < 6) return;
  const uint8_t seq = d[1];
  const uint8_t cmd = d[2];
  const uint8_t field = d[3];
  const uint16_t val = (uint16_t)d[4] | ((uint16_t)d[5] << 8);

  uint8_t res = 0;
  uint16_t out = 0;

  if (cmd == 0) {                       // 读
    switch (field) {
      case 1: out = (uint16_t)(g_cfg.joy_deadzone_mv + 0.5f); break;
      case 2: out = (uint16_t)g_outMode; break;
      case 3: {
        float r = g_railMv;
        out = (uint16_t)(r < 0 ? 0 : (r > 65535 ? 65535 : r + 0.5f));
        break;
      }
      case 4: out = g_profIdx; break;
      case 6: out = FW_VER_NUM; break;
      case 10: out = 0; break;         // v0.9.50：校准命令回读占位（结果以写应答为准）
      case 11: case 12: case 13: case 14: case 15: {
        // v0.9.50：实时原始 mV，与串口 v 命令同源（环形缓冲最新一帧 raw[]）
        // v0.9.51：用 copyLatestSample 而不是 wr != g_rd，避免主循环已消费时全部读成 0
        SampleRec s;
        if (copyLatestSample(&s)) {
          float m = s.raw[field - 11];
          out = (uint16_t)(m < 0 ? 0 : (m > 65535 ? 65535 : m + 0.5f));
        } else {
          out = 0;
        }
        break;
      }
      default: res = 1; break;
    }
  } else if (cmd == 1) {                // 写
    // v0.9.39：手机端在「某套命名档案」下改死区/模式，除了落 NVS 当前值（saveParams），
    // 还要回写该档案槽，否则切走再切回来旧值又把修改盖掉（「自定义不能随便调」）。
    // 未归档（g_profType==0）时只改当前值，不凭空造档案。
    const bool inProfile = (g_profType >= 1 && g_profType <= PROFILE_N);
    switch (field) {
      case 1:
        // v0.9.56（P0-4）：与串口 +/- 共用 config.h 的 DEADZONE_MIN_MV/MAX_MV（29—145 mV，即 2%—10%）。
        // 原先这里收 10—400 mV，串口路径却钳 44—116，同一参数两条写入路径校验范围不一致。
        if (val < DEADZONE_MIN_MV || val > DEADZONE_MAX_MV) {
          res = 2;
        } else {
          g_cfg.joy_deadzone_mv = (float)val;
          saveParams();
          if (inProfile) profileSave(g_profType);
          out = val;
        }
        break;
      case 2:
        if (val > 2) {
          res = 2;
        } else {
          g_outMode = (uint8_t)val;
          saveParams();
          if (inProfile) profileSave(g_profType);
          out = g_outMode;
        }
        break;
      case 4:
        if (val < 1 || val > PROFILE_N) {
          res = 2;
        } else if (!profileLoad((uint8_t)val)) {
          res = 3;                      // 空槽：只改了目标套，参数没动
          out = g_profIdx;
        } else {
          out = g_profIdx;
        }
        break;
      case 10:                          // v0.9.50：App 校准引导
        if (val == 1) {
          clearExtremes();
          Serial.println("# ext: reset (app)");
          out = 1;
        } else if (val == 2) {
          res = runCalibFromLatest(true);
          out = 2;
        } else if (val == 3) {
          res = runCalibFromLatest(false);
          out = 3;
        } else {
          res = 2;
        }
        break;
      default: res = 1; break;
    }
  } else {
    res = 1;
  }

  paramReply(ip, port, seq, field, out, res);
  if (cmd == 1 || res != 0) {
    Serial.printf("# app: %s field=%u val=%u -> res=%u out=%u\r\n",
                  cmd == 0 ? "get" : "set", (unsigned)field, (unsigned)val,
                  (unsigned)res, (unsigned)out);
  }
}

// v0.9.48：维护命令 C/S 用。C 删除当前槽的 pN 键（用于验收 T11③ 空档案拒绝），
// 不擦其他槽和标定；S 恢复四套出厂预设（只覆盖 p1..p4，不动 A/B 当前值）。
static bool profileClear(uint8_t n) {
  if (n < 1 || n > PROFILE_N) {
    Serial.printf("# prof: index %u out of range 1..%d\r\n", (unsigned)n, PROFILE_N);
    return false;
  }
  if (!g_nvs.begin(NVS_NAMESPACE, false)) {
    Serial.println("# prof: nvs open for clear failed");
    return false;
  }
  bool ok = g_nvs.remove(profileKey(n));
  g_nvs.end();
  if (ok) Serial.printf("# prof: slot %u cleared -> empty (NVS key removed)\r\n", (unsigned)n);
  else Serial.printf("# prof: slot %u clear failed\r\n", (unsigned)n);
  return ok;
}

static bool profileReseedDefaults() {
  if (!g_nvs.begin(NVS_NAMESPACE, false)) {
    Serial.println("# prof: nvs open for reseed failed");
    return false;
  }
  g_nvs.remove(PROFILE_KEY_SEED);
  g_nvs.end();
  Serial.println("# prof: restore factory presets p1..p4 (overwrites all 4 slots)");
  return profileSeedDefaultsIfNeeded();
}

static void profileList() {
  Serial.printf("# prof: current=%u of %d\r\n", (unsigned)g_profIdx, PROFILE_N);
  for (uint8_t i = 1; i <= PROFILE_N; i++) {
    ParamBlob b;
    if (readSlot(profileKey(i), &b))
      Serial.printf("# prof:  %u = seq=%lu dz=%.0f knee=%.2f gain=%.2f mode=%d%s\r\n",
                    (unsigned)i, (unsigned long)b.seq, (double)b.dz, (double)b.knee,
                    (double)b.gain, (int)b.mode, (i == g_profIdx) ? "  <= current" : "");
    else
      Serial.printf("# prof:  %u = empty%s\r\n", (unsigned)i, (i == g_profIdx) ? "  <= current" : "");
  }
}

// ---------------- v0.9.45：四套差异化出厂预设 ----------------
// 之前四套只有死区不同（75/90/105/116），曲线都是 knee=0.30/gain=0.15，切档案手感几乎一样。
// 现在按玩法把差异做进档案本身，且不改变 ParamBlob 92 B 布局（云端 E/F 兼容）：
//   1 竞速：dz=60 mV，knee=0.40/gain=0.30 → 内圈斜率 0.75、外圈 1.17，接近线性、转向直接
//   2 精准：dz=73 mV（v0.9.49，默认 5% 半径），knee=0.45/gain=0.15 → 内圈斜率 0.33、外圈 1.55，中位附近细调、外圈甩枪快
//   3 格斗：dz=105 mV，knee=0.25/gain=0.25 → 内/外斜率均 1.00，去死区后严格线性，搓方向更直
//   4 自定义：dz=75 mV，knee=0.30/gain=0.15 → 编译期默认曲线，留给用户按 App 自行微调
// 四套都保持 OUT_BOTH（双模），这样手机 App 仍能看到实时输入/参数，不会被切成 HID-only 断遥测。
struct ProfilePreset {
  float dz;
  float knee;
  float gain;
  uint8_t mode;
};
static const ProfilePreset kProfilePresets[PROFILE_N] = {
  { 60.0f, 0.40f, 0.30f, OUT_BOTH },  // p1 竞速
  { 73.0f, 0.45f, 0.15f, OUT_BOTH },  // p2 精准（v0.9.49：90→73 mV，73/1450≈5.03%，对齐任务书默认 5%）
  {105.0f, 0.25f, 0.25f, OUT_BOTH },  // p3 格斗
  { 75.0f, 0.30f, 0.15f, OUT_BOTH },  // p4 自定义
};

// 首次升级到 v0.9.45（或以后递增 PROFILE_SEED_VER）时，把四套预设写入 NVS。
// 只写 p1..p4，不动 A/B 当前参数；是否把当前套同步成预设由调用方负责。
// 用独立的 profv 标记，之后用户改过的档案不会被后续上电覆盖。
static bool profileSeedDefaultsIfNeeded() {
  if (!g_nvs.begin(NVS_NAMESPACE, false)) {
    Serial.println("# prof: seed open nvs failed");
    return false;
  }
  uint8_t v = g_nvs.getUChar(PROFILE_KEY_SEED, 0);
  if (v >= PROFILE_SEED_VER) {
    g_nvs.end();
    return false;
  }
  bool ok = true;
  for (uint8_t i = 0; i < PROFILE_N; i++) {
    ParamBlob b;
    fillBlob(&b);
    b.dz = kProfilePresets[i].dz;
    b.knee = kProfilePresets[i].knee;
    b.gain = kProfilePresets[i].gain;
    b.mode = kProfilePresets[i].mode;
    b.seq = 1;
    b.crc = blobCrc(&b);
    size_t w = g_nvs.putBytes(profileKey((uint8_t)(i + 1)), &b, sizeof(b));
    if (w != sizeof(b)) {
      Serial.printf("# prof: seed WRITE FAILED p%u (%u/%u)\r\n",
                    (unsigned)(i + 1), (unsigned)w, (unsigned)sizeof(b));
      ok = false;
      break;
    }
  }
  if (ok) g_nvs.putUChar(PROFILE_KEY_SEED, (uint8_t)PROFILE_SEED_VER);
  g_nvs.end();
  if (ok) Serial.println("# prof: seeded 4 presets v1 (p1 竞速 / p2 精准 / p3 格斗 / p4 自定义)");
  return ok;
}

// ---------------- 体感通道（MPU6050 / GY-521） ----------------
// 报告 §2.1(8)/§2.3.2 的口径：100 Hz 读六轴 → 互补滤波 → 10 帧/s 用 6 B 的 0xAA 帧上报。
// 为什么要单独一帧而不是塞进 16 B 主帧：主帧长度是 M18 与上位机解析的既成约定，
// 改长度要连带改两端与全部历史日志解析器；体感只有 10 帧/s，独立帧省事且可单独关闭。
// 体感参数（死区 6°、甩动 120 °/s）走编译期常量，不进 ParamBlob —— 92 B 布局被
// M33 的云端档案占着，改布局等于把已经验收的托管功能推倒重来。
#if VIBE_ENABLE
static bool     g_vibeOk = false;
static float    g_vPitch = 0, g_vRoll = 0;
static float    g_vPitchOfs = 0, g_vRollOfs = 0;   // v0.9.43：水平零位偏移（串口大写 Y 标定）
static float    g_vGxOfs = 0, g_vGyOfs = 0, g_vGzOfs = 0; // v0.9.43：开机静止陀螺零偏
static float    g_vGx = 0, g_vGy = 0, g_vGz = 0;
static float    g_vOmega = 0;          // 三轴合角速度，°/s
static uint8_t  g_vStat = 0;           // bit0 倾角饱和, bit1 甩动
static uint32_t g_vLastSampleMs = 0;
static uint32_t g_vFlickUntilMs = 0;
static uint32_t g_vFrameMs = 0;
static uint32_t g_vFrames = 0;

static bool mpuRegWrite(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(VIBE_ADDR);
  Wire.write(reg);
  Wire.write(val);
  return Wire.endTransmission() == 0;
}

static bool vibeBegin() {
  // 与 OLED 共用 I2C。OLED 关掉时这里就是唯一的初始化点，所以无条件调一次；
  // ESP32 的 Wire.begin() 重复调用只会重设一次外设，不会打断已接好的总线。
  Wire.begin(PIN_OLED_SDA, PIN_OLED_SCL, OLED_I2C_HZ);

  Wire.beginTransmission(VIBE_ADDR);
  Wire.write(0x75);                       // WHO_AM_I
  if (Wire.endTransmission(false) != 0) {
    Serial.printf("# vibe: no ack at 0x%02X (MPU6050 未接？检查 GPIO8/9 与 AD0 接地)\r\n", VIBE_ADDR);
    return false;
  }
  Wire.requestFrom((int)VIBE_ADDR, 1);
  uint8_t who = Wire.available() ? Wire.read() : 0;

  // 悬空判定一：I2C 线上什么都没接时，SDA 浮空也能"假 ACK"——OLED 在 12-07 就踩过
  // （docs/项目状态.md 那条"# oled: ok 是假阳性"）。真 MPU6050 的 WHO_AM_I 是 0x68，
  // 克隆片常见 0x70/0x71/0x73/0x98，但绝不会是 0x00 或 0xFF。
  if (who == 0x00 || who == 0xFF) {
    Serial.printf("# vibe: 0x%02X 有 ACK 但 WHO_AM_I=0x%02X，判为悬空/未接，体感关闭\r\n",
                  VIBE_ADDR, who);
    return false;
  }

  mpuRegWrite(0x6B, 0x01);   // 退出睡眠，时钟取 X 轴陀螺 PLL
  mpuRegWrite(0x19, 0x09);   // 采样分频 9 → 1 kHz/(1+9) = 100 Hz
  mpuRegWrite(0x1A, 0x03);   // DLPF 44 Hz，压掉摇杆振动的机械噪声
  mpuRegWrite(0x1B, 0x08);   // 陀螺 ±500 °/s
  mpuRegWrite(0x1C, 0x00);   // 加速度 ±2 g
  delay(20);                 // 等 DLPF 稳定，第一帧数据才可信

  // 悬空判定二：配置完真读一帧。假 ACK 的寄存器常常读回全 0x00 或全 0xFF，
  // 真传感器静止时至少加速度 Z 轴是 1 g（≈16384），不可能 14 B 全是 0/FF。
  Wire.beginTransmission(VIBE_ADDR);
  Wire.write(0x3B);
  bool readOk = (Wire.endTransmission(false) == 0) && (Wire.requestFrom((int)VIBE_ADDR, 14) == 14);
  bool anyNonPad = false;
  if (readOk) {
    for (int i = 0; i < 14; i++) {
      uint8_t v = (uint8_t)Wire.read();
      if (v != 0x00 && v != 0xFF) anyNonPad = true;
    }
  }
  if (!readOk || !anyNonPad) {
    Serial.printf("# vibe: 0x%02X 读回 14 B 全 0/全 FF（假 ACK 或未接），体感关闭\r\n", VIBE_ADDR);
    return false;
  }

  // v0.9.43：开机静止陀螺零偏校准。未校时实测 gx 零偏 4–5 °/s，互补滤波
  // α=0.02@100Hz 会把零偏折成约 0.5×gx ≈ 2° 的稳态 roll 偏置。
  float sgx = 0, sgy = 0, sgz = 0;
  int gn = 0;
  for (int i = 0; i < 50; i++) {
    Wire.beginTransmission(VIBE_ADDR);
    Wire.write(0x43);                       // GYRO_XOUT_H 起 6 B
    if (Wire.endTransmission(false) == 0 && Wire.requestFrom((int)VIBE_ADDR, 6) == 6) {
      uint8_t gb[6];
      for (int j = 0; j < 6; j++) gb[j] = Wire.read();
      sgx += (int16_t)((gb[0] << 8) | gb[1]) / 65.5f;
      sgy += (int16_t)((gb[2] << 8) | gb[3]) / 65.5f;
      sgz += (int16_t)((gb[4] << 8) | gb[5]) / 65.5f;
      gn++;
    }
    delay(2);
  }
  if (gn > 0) {
    g_vGxOfs = sgx / gn;
    g_vGyOfs = sgy / gn;
    g_vGzOfs = sgz / gn;
  }

  g_vibeOk = true;
  g_vLastSampleMs = millis();
  Serial.printf("# vibe: mpu6050 ok who=0x%02X | %d Hz -> 0x%02X %d B @ %d Hz\r\n",
                who, VIBE_HZ, VIBE_MAGIC, VIBE_SIZE, 1000 / VIBE_FRAME_MS);
  Serial.printf("# vibe: gyro bias x/y/z=%.2f/%.2f/%.2f dps (n=%d)\r\n",
                (double)g_vGxOfs, (double)g_vGyOfs, (double)g_vGzOfs, gn);
  return true;
}

// 每轮主循环调；自己按 VIBE_HZ 节流，返回前不会阻塞。
static void vibeUpdate(uint32_t mnow) {
  if (!g_vibeOk) return;
  if (mnow - g_vLastSampleMs < (uint32_t)(1000 / VIBE_HZ)) return;

  float dt = (mnow - g_vLastSampleMs) / 1000.0f;
  g_vLastSampleMs = mnow;
  if (dt <= 0 || dt > 0.2f) dt = 1.0f / VIBE_HZ;   // 主循环被卡过就按标称步长补

  Wire.beginTransmission(VIBE_ADDR);
  Wire.write(0x3B);                                // ACCEL_XOUT_H 起 14 B
  if (Wire.endTransmission(false) != 0) return;
  if (Wire.requestFrom((int)VIBE_ADDR, 14) != 14) return;
  uint8_t b[14];
  for (int i = 0; i < 14; i++) b[i] = Wire.read();

  int16_t ax = (int16_t)((b[0] << 8) | b[1]);
  int16_t ay = (int16_t)((b[2] << 8) | b[3]);
  int16_t az = (int16_t)((b[4] << 8) | b[5]);
  int16_t gx = (int16_t)((b[8] << 8) | b[9]);
  int16_t gy = (int16_t)((b[10] << 8) | b[11]);
  int16_t gz = (int16_t)((b[12] << 8) | b[13]);

  const float kA = 16384.0f;   // ±2 g
  const float kG = 65.5f;      // ±500 °/s
  float axg = ax / kA, ayg = ay / kA, azg = az / kA;
  g_vGx = gx / kG - g_vGxOfs;
  g_vGy = gy / kG - g_vGyOfs;
  g_vGz = gz / kG - g_vGzOfs;

  // 加速度解算的绝对倾角：只能给低频基准，抖动大，恰好用来"纠"陀螺积分漂移
  float pitchA = atan2f(-axg, sqrtf(ayg * ayg + azg * azg)) * 57.29578f;
  float rollA  = atan2f(ayg, azg) * 57.29578f;

  // 互补滤波：陀螺负责快变化、加速度负责不漂。α=0.02 @100 Hz → τ≈0.5 s
  g_vPitch = (1.0f - VIBE_ALPHA) * (g_vPitch + g_vGy * dt) + VIBE_ALPHA * pitchA;
  g_vRoll  = (1.0f - VIBE_ALPHA) * (g_vRoll  + g_vGx * dt) + VIBE_ALPHA * rollA;
  g_vOmega = sqrtf(g_vGx * g_vGx + g_vGy * g_vGy + g_vGz * g_vGz);

  g_vStat = 0;
  float dp = g_vPitch - g_vPitchOfs;
  float dr = g_vRoll - g_vRollOfs;
  if (dp > VIBE_TILT_MAX || dp < -VIBE_TILT_MAX ||
      dr > VIBE_TILT_MAX || dr < -VIBE_TILT_MAX) g_vStat |= 0x01;
  if (g_vOmega > VIBE_FLICK_DPS) g_vFlickUntilMs = mnow + VIBE_FLICK_HOLD;
  if (g_vFlickUntilMs && mnow < g_vFlickUntilMs) g_vStat |= 0x02;

  // —— 0xAA 帧：10 帧/s ——
  // 6 B = magic | pitch(int8,°) | roll(int8,°) | ω(uint8, 4 °/s 一格) | status | 保留
  if (mnow - g_vFrameMs < VIBE_FRAME_MS) return;
  g_vFrameMs = mnow;
  if (g_standby || g_outMode == OUT_HID) return;       // 与主帧一致：待机/HID 模式停发
  if (WiFi.softAPgetStationNum() == 0) return;         // 没人在听就别占空口

  float pf = g_vPitch - g_vPitchOfs, rf = g_vRoll - g_vRollOfs;
  if (pf > VIBE_TILT_MAX) pf = VIBE_TILT_MAX;
  if (pf < -VIBE_TILT_MAX) pf = -VIBE_TILT_MAX;
  if (rf > VIBE_TILT_MAX) rf = VIBE_TILT_MAX;
  if (rf < -VIBE_TILT_MAX) rf = -VIBE_TILT_MAX;
  pf = (pf > -VIBE_TILT_DZ && pf < VIBE_TILT_DZ) ? 0.0f : pf;   // 倾斜死区
  rf = (rf > -VIBE_TILT_DZ && rf < VIBE_TILT_DZ) ? 0.0f : rf;

  float wq = g_vOmega / 4.0f;
  if (wq > 255.0f) wq = 255.0f;

  uint8_t f[VIBE_SIZE];
  f[0] = VIBE_MAGIC;
  f[1] = (uint8_t)(int8_t)lroundf(pf);
  f[2] = (uint8_t)(int8_t)lroundf(rf);
  f[3] = (uint8_t)lroundf(wq);
  f[4] = g_vStat;
  f[5] = 0;

  udp.beginPacket(HOST_IP, UDP_PORT);
  udp.write(f, VIBE_SIZE);
  udp.endPacket();
  g_vFrames++;
}

static bool vibeZeroLevel() {
  if (!g_vibeOk) {
    Serial.println("# vibe: not initialised (0x68 无应答)");
    return false;
  }
  float sp = 0, sr = 0;
  int n = 0;
  for (int i = 0; i < 20; i++) {
    Wire.beginTransmission(VIBE_ADDR);
    Wire.write(0x3B);
    if (Wire.endTransmission(false) == 0 && Wire.requestFrom((int)VIBE_ADDR, 14) == 14) {
      uint8_t b[14];
      for (int j = 0; j < 14; j++) b[j] = Wire.read();
      float ax = (int16_t)((b[0] << 8) | b[1]) / 16384.0f;
      float ay = (int16_t)((b[2] << 8) | b[3]) / 16384.0f;
      float az = (int16_t)((b[4] << 8) | b[5]) / 16384.0f;
      sp += atan2f(-ax, sqrtf(ay * ay + az * az)) * 57.29578f;
      sr += atan2f(ay, az) * 57.29578f;
      n++;
    }
    delay(10);
  }
  if (n < 5) {
    Serial.println("# vibe: level zero failed (accel read)");
    return false;
  }
  g_vPitchOfs = sp / n;
  g_vRollOfs = sr / n;
  g_vPitch = g_vPitchOfs;   // 让互补滤波状态直接落到新零位，避免收敛瞬态
  g_vRoll = g_vRollOfs;
  Serial.printf("# vibe: level zeroed pitch_ofs=%.1f roll_ofs=%.1f deg (n=%d)\r\n",
                (double)g_vPitchOfs, (double)g_vRollOfs, n);
  return true;
}

static void vibePrint() {
  if (!g_vibeOk) {
    Serial.println("# vibe: not initialised (0x68 无应答)");
    return;
  }
  float dp = g_vPitch - g_vPitchOfs;
  float dr = g_vRoll - g_vRollOfs;
  Serial.printf("# vibe: pitch=%.1f roll=%.1f deg | ofs=%.1f/%.1f | g=%.1f/%.1f/%.1f dps | |w|=%.1f | stat=0x%02X | frames=%lu\r\n",
                (double)dp, (double)dr, (double)g_vPitchOfs, (double)g_vRollOfs,
                (double)g_vGx, (double)g_vGy, (double)g_vGz,
                (double)g_vOmega, (unsigned)g_vStat, (unsigned long)g_vFrames);
}
#endif  // VIBE_ENABLE

// ---------------- Wi-Fi NVS 急救（v0.9.6） ----------------
// 用于"softAP() 返回 true、AP_START 事件也到，但射频不发信标、手机电脑都搜不到"。
// 只清 Wi-Fi 驱动自己的两个命名空间，摇杆标定（"dwgc"）原样保留。
static void purgeWifiNvs() {
  const char *nsList[2] = { "nvs.net80211", "phy" };
  for (int i = 0; i < 2; i++) {
    nvs_handle_t h = 0;
    esp_err_t e = nvs_open(nsList[i], NVS_READWRITE, &h);
    if (e != ESP_OK) {
      Serial.printf("# purge %s: open failed (%d)\r\n", nsList[i], (int)e);
      continue;
    }
    esp_err_t e2 = nvs_erase_all(h);
    esp_err_t e3 = nvs_commit(h);
    nvs_close(h);
    Serial.printf("# purge %s: erase=%d commit=%d\r\n", nsList[i], (int)e2, (int)e3);
  }
  Serial.println("# purge: done, restarting in 1 s");
}

// ---------------- 一键校准：把累计到的极值写进校准（任务书 1(5)） ----------------
// 顺序是"先零点、后极值"：零点由当前姿态给出，极值由上电以来推到的端点给出。
// 每轴独立判断——只推过一侧的轴，另一侧保留标称边界，不会做出单边曲线。
static void applyExtremes() {
  const float ctr[4] = { g_cal.off_x, g_cal.off_y, g_cal.off_x2, g_cal.off_y2 };
  const char *nm[4] = { "LX", "LY", "RX", "RY" };
  for (int i = 0; i < 4; i++) {
    float lo = g_extLo[i], hi = g_extHi[i];
    if (hi - lo < JS_EXT_MIN_SPAN_MV) {
      g_cfg.ax_min_mv[i] = (float)ADC_MIN_MV;
      g_cfg.ax_max_mv[i] = (float)ADC_SAT_MV;
      Serial.printf("# ext %s: span %.0f mV < %.0f, keep nominal 0/%.0f\r\n",
                    nm[i], hi - lo, (double)JS_EXT_MIN_SPAN_MV, (double)ADC_SAT_MV);
      continue;
    }
    // 极值的哪一段低于/高于中位，就归到哪一侧；没跨过中位的那侧按标称补
    g_cfg.ax_min_mv[i] = (lo < ctr[i]) ? lo : (float)ADC_MIN_MV;
    g_cfg.ax_max_mv[i] = (hi > ctr[i]) ? hi : (float)ADC_SAT_MV;
    Serial.printf("# ext %s: %.0f..%.0f mV  center %.0f  -> use %.0f..%.0f\r\n",
                  nm[i], lo, hi, ctr[i],
                  g_cfg.ax_min_mv[i], g_cfg.ax_max_mv[i]);
  }
  // 扳机两侧跨度各自独立：只扣过一半的，另一半仍用编译期常数
  // v0.9.40：单侧实测必须 >= TRIG_SPAN_MIN_MV（标称的 0.9 倍）才采纳。
  //   原门槛「总摆幅 ≥200 mV 且单侧 >50 mV」太松：上电后只轻推过一点（或扳机自己漂了几十 mV）
  //   就按 c，会把跨度写成 60—300 mV，之后刚推一点就 ±1000，且随 saveParams/档案落盘。
  float tlo = g_extTrigLo, thi = g_extTrigHi, tc = g_cal.trig_center_mv;
  if (thi - tlo >= JS_EXT_MIN_SPAN_MV) {
    float negSpan = tc - tlo, posSpan = thi - tc;
    bool negOk = (negSpan >= TRIG_SPAN_MIN_MV && negSpan <= TRIG_SPAN_MAX_MV);
    bool posOk = (posSpan >= TRIG_SPAN_MIN_MV && posSpan <= TRIG_SPAN_MAX_MV);
    if (negOk) g_cal.trig_span_neg_mv = negSpan;
    if (posOk) g_cal.trig_span_pos_mv = posSpan;
    Serial.printf("# ext TRIG: %.0f..%.0f mV center %.0f -> span -%.0f/+%.0f (neg %s, pos %s)\r\n",
                  tlo, thi, tc, g_cal.trig_span_neg_mv, g_cal.trig_span_pos_mv,
                  negOk ? "learned" : "kept: sweep not full", posOk ? "learned" : "kept: sweep not full");
  } else {
    Serial.printf("# ext TRIG: span %.0f mV too small, keep nominal -%.0f/+%.0f\r\n",
                  thi - tlo, g_cal.trig_span_neg_mv, g_cal.trig_span_pos_mv);
  }
}

// v0.9.50：串口 c/z 与 App 校准引导共用同一实现，保证「手机点完成」和「串口按 c」完全等价。
// 返回值 0=成功，4=暂无采样或原始值不合理（悬空/断线保护，拒绝写入）。
// 注意顺序：先 zeroBaseSnapshot() 再 saveParams()，否则 fillBlob() 取的还是旧基准，
// 新标定的中位不会落进 A/B 与当前档案槽（校准后断电又回到旧零点）。
static uint8_t runCalibFromLatest(bool withExtremes) {
  // v0.9.51：主循环每 20 ms 发送时推进 g_rd，命令处理时常常 g_rd == g_wr；
  // 必须按“最近一帧已写入”取样本，不能用 wr == g_rd 判无样本（否则 App 校准经常被拒）。
  SampleRec s;
  if (!copyLatestSample(&s)) {
    if (withExtremes) Serial.println("# cal: refused, no sample yet");
    else Serial.println("# zero: refused, no sample yet");
    return 4;
  }
  if (!centersOk(s.raw[0], s.raw[1], s.raw[2], s.raw[3], s.raw[4])) {
    if (withExtremes)
      Serial.printf("# cal: refused, raw LX=%.0f LY=%.0f RX=%.0f RY=%.0f T=%.0f mV look disconnected\r\n",
                    s.raw[0], s.raw[1], s.raw[2], s.raw[3], s.raw[4]);
    else
      Serial.printf("# zero: refused, raw LX=%.0f LY=%.0f RX=%.0f RY=%.0f T=%.0f mV look disconnected\r\n",
                    s.raw[0], s.raw[1], s.raw[2], s.raw[3], s.raw[4]);
    return 4;
  }
  g_cal.off_x = s.raw[0];
  g_cal.off_y = s.raw[1];
  g_cal.off_x2 = s.raw[2];
  g_cal.off_y2 = s.raw[3];
  g_cal.trig_center_mv = s.raw[4];
  if (withExtremes) {
    Serial.printf("# calibrated center L=%.0f/%.0f R=%.0f/%.0f T=%.0f mV\r\n",
                  g_cal.off_x, g_cal.off_y, g_cal.off_x2, g_cal.off_y2,
                  g_cal.trig_center_mv);
    applyExtremes();
  } else {
    Serial.printf("# zero: center L=%.0f/%.0f R=%.0f/%.0f T=%.0f mV (spans untouched)\r\n",
                  g_cal.off_x, g_cal.off_y, g_cal.off_x2, g_cal.off_y2,
                  g_cal.trig_center_mv);
  }
  zeroBaseSnapshot();   // 新标定即新基准，跟踪量归零
  saveParams();         // 落盘的是新基准（fillBlob 取 g_zeroBase）
  // 已归档时同步写回当前档案槽，避免 App 切走再切回时又读到旧校准
  if (g_profType >= 1 && g_profType <= PROFILE_N) profileSave(g_profType);
  return 0;
}

// ---------------- 本地显示与指示灯（任务书 1(6)） ----------------
#if OLED_ENABLE
static void oledBegin() {
  Wire.begin(PIN_OLED_SDA, PIN_OLED_SCL, OLED_I2C_HZ);
  g_oledOk = g_oled.begin(SSD1306_SWITCHCAPVCC, OLED_I2C_ADDR);
  if (!g_oledOk) {
    Serial.println("# oled: not found (SDA=8 SCL=9 addr=0x3C), display disabled");
    return;
  }
  g_oled.clearDisplay();
  g_oled.setTextColor(SSD1306_WHITE);
  g_oled.setTextSize(1);
  g_oled.setCursor(0, 0);
  g_oled.printf("DWGC joystick %s\n", FW_VERSION);
  g_oled.println("initialising...");
  g_oled.display();
  Serial.printf("# oled: ok (128x64 @0x%02X)\r\n", OLED_I2C_ADDR);
  // v0.9.19：刷新任务放在 OLED 初始化之后起，先有设备再谈刷屏
  xTaskCreatePinnedToCore(oledTask, "oled", 4096, nullptr, 1, nullptr, 0);
}
#endif

// 电池剩余百分比：只有在分压接电池时才成立（VBAT_SRC=1）。
// 接 3V3 轨时 LDO 恒定输出，百分比没有物理意义，所以不显示数字。
static uint8_t batPercent() {
#if VBAT_SRC
  float v = g_railMv;
  const float lo = (float)BAT_EMPTY_MV, hi = (float)BAT_FULL_MV;
  if (v <= lo) return 0;
  if (v >= hi) return 100;
  return (uint8_t)((v - lo) * 100.0f / (hi - lo) + 0.5f);
#else
  return 0;
#endif
}

#if OLED_ENABLE
// 全屏重画的代价是 1 KB I2C 传输（400 kHz 下约 25 ms）。
// 刷新周期 500 ms，相当于 5% 占空；采样跑在 esp_timer 任务里不受影响，
// 主循环延迟 25 ms 也远小于环形缓冲的 256 帧余量。
static void oledDraw() {
  if (!g_oledOk || !g_oledOn) return;
  if (g_wr == 0) return;  // v0.9.19：任务一起来就跑，环形缓冲还没有样本时先不画
  // v0.9.9：改画原始采样值，不再画 pkt.*。
  // pkt 是对外发送的报文，断链（g_linkLost=1）时轴值被强制回中成 0；
  // 裸板调试没有客户端，屏幕上 X/Y/X2/Y2/T 就永远是 0，看着像"推杆没反应"。
  // 断线回中只该作用于 UDP/HID 两条对外输出，本地显示必须看真实值 ——
  // 2026-12-08 的 CSV 已经这样改过，这次把 OLED 补齐。
  uint32_t wrNow = g_wr;
  SampleRec s = g_ring[(wrNow - 1) & (RING_CAP - 1)];
  g_oled.clearDisplay();
  g_oled.setTextSize(1);
  g_oled.setTextColor(SSD1306_WHITE);
  g_oled.setCursor(0, 0);

  const char *md = (g_outMode == OUT_HID)   ? "HID "
                   : (g_outMode == OUT_UDP) ? "UDP "
                                            : "BOTH";
  g_oled.printf("DWGC %s out=%s\n", FW_VERSION, md);

  int mv = (int)(g_railMv + 0.5f);
#if VBAT_SRC
  g_oled.printf("BAT%3d%% %d.%02dV %s\n", (int)batPercent(), mv / 1000, (mv % 1000) / 10,
                g_batLow ? "LOW" : "OK");
#else
  g_oled.printf("PWR %d.%02dV %s\n", mv / 1000, (mv % 1000) / 10,
                g_batLow ? "LOW!" : "EXT OK");
#endif

  int n = WiFi.softAPgetStationNum();
  g_oled.printf("LNK %d %s %s\n", n, g_ackSeen ? "ack" : "stn",
                g_linkLost ? "LOST" : "ok");

  g_oled.printf("X %5d  Y %5d\n", s.x, s.y);
  g_oled.printf("X2%5d  Y2%5d\n", s.x2, s.y2);
  g_oled.printf("T %4d  btn %c%c%c\n", s.trig,
                (s.buttons & 0x01) ? 'A' : '-',
                (s.buttons & 0x02) ? 'B' : '-',
                (s.buttons & 0x04) ? 'C' : '-');
  g_oled.printf("dz %dmV  drift %s\n", (int)(g_cfg.joy_deadzone_mv + 0.5f),
                g_driftAlarm ? "ALARM" : "ok");
  g_oled.printf("idle %lus %s\n",
                (unsigned long)((millis() - g_lastActivityMs) / 1000),
                g_standby ? "STANDBY" : "");
  g_oled.display();
}

// v0.9.19：OLED 刷新搬到独立任务。
//   原来在主循环里每 500 ms 调一次 oledDraw()，一次全屏 = 1 KB I2C @400 kHz ≈ 25 ms，
//   这 25 ms 里主循环（含发送判定）整段停住 —— 12-12 实测 M11 按键时延 max 26.1 ms，
//   与这个数完全吻合（占空 5%，64 次按键撞 2—3 次）。
//   搬到 core 0 的低优先级任务后，主循环只剩发送与统计，按键最坏 ≈ 采样 5 ms + 发送周期 10 ms。
//   I2C 只有 OLED 一个设备，无需加锁；g_ring 是单生产者多读者，读快照安全。
static void oledTask(void *arg) {
  (void)arg;
  for (;;) {
    oledDraw();
    vTaskDelay(pdMS_TO_TICKS(OLED_REFRESH_MS));
  }
}
#endif

// ---------------- 深度休眠入口（v0.9.23） ----------------
// 自动关机与串口 o 命令共用这一处，避免两处逻辑漂移。
static void doDeepSleep() {
#if OLED_ENABLE
  if (g_oledOk) {
    g_oled.clearDisplay();
    g_oled.display();
  }
#endif
  neopixelWrite(PIN_RGB, 0, 0, 0);
  // 关键（12-12 实测踩到）：S3 深睡会关掉数字域的内部上拉。本机三只按键是纯 INPUT_PULLUP、
  // 没有外部电阻，睡眠瞬间引脚悬空变低 → EXT1 ANY_LOW 立刻判成"按下" → **睡 1 秒就醒**
  // （日志：18:48:21 auto power off，18:48:22 端口就回来了，18:48:52 重新进待机）。
  // 所以在 RTC 域把 A/B 重新拉高，睡眠期间一直保持。
  // 代价：RTC 上拉约 45 kΩ，两路合计多约 150 µA 静态电流，报告里的"≈10 µA"要按实测口径改写。
  rtc_gpio_pullup_en((gpio_num_t)PIN_BTN_A);
  rtc_gpio_pulldown_dis((gpio_num_t)PIN_BTN_A);
  rtc_gpio_pullup_en((gpio_num_t)PIN_BTN_B);
  rtc_gpio_pulldown_dis((gpio_num_t)PIN_BTN_B);
  // 唤醒源 1：按键 A(18) / B(21) 任意拉低。C 键 GPIO47 不在 RTC 域（仅 0—21），不能做唤醒源。
  const uint64_t mask = (1ULL << PIN_BTN_A) | (1ULL << PIN_BTN_B);
  esp_sleep_enable_ext1_wakeup_io(mask, ESP_EXT1_WAKEUP_ANY_LOW);
  // 唤醒源 2：RTC 定时器兜底。醒来等于复位重启，走一遍 setup —— 保证设备不会变砖。
  esp_sleep_enable_timer_wakeup((uint64_t)POWEROFF_WAKE_PERIOD_S * 1000000ULL);
  esp_deep_sleep_start();
}

// 板载 RGB 指示灯：没有 OLED 也有本地提示（任务书 1(6) 低电量提醒 / 无线异常本地提示）。
// 亮度刻意压低，长时间盯着不刺眼；待机全灭。
static void ledUpdate() {
  uint8_t r = 0, g = 0, b = 0;
  if (g_standby) { r = g = b = 0; }  // 待机：灭
  else if (g_batLow) {
    r = 255;
  }  // 低电：红
  else if (g_linkLost) {
    r = 128;
    g = 96;
  }  // 断链：黄
  else if (g_driftAlarm) {
    b = 255;
    r = 64;
  }                 // 漂移：紫
  else { g = 24; }  // 正常：暗绿
  neopixelWrite(PIN_RGB, r, g, b);
}

// ---------------- v0.9.24：M14 对照实验的协议限制 ----------------
// WIFI_LEGACY_ONLY=1 时把 AP 限定在 11b/11g，关掉 11n 与它的 A-MPDU 聚合，
// 用于验证 5 m 长尾（成串丢包）是否来自聚合重传。softAP() 每次重开都会重置
// 协议配置，所以 setup 与串口 w 重试两条路径都必须调用本函数。
static void applyWifiProtocol() {
#if WIFI_LEGACY_ONLY
  esp_err_t err = esp_wifi_set_protocol(WIFI_IF_AP, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G);
  Serial.printf("# wifi: legacy_only=1 set_protocol=%s\r\n",
                err == ESP_OK ? "ok" : esp_err_to_name(err));
#endif
}

// ---------------- 初始化 ----------------
// ================= OneNET MQTT：M33 档案云端托管（v0.9.28） =================
// 设计与口径：
//   档案 = NVS 里那份 ParamBlob（92 B：五路中位、死区、折线、四轴极值、模式），
//   序列化成 184 个 hex 字符塞进物模型属性 cfg_archive（string），一条 MQTT 就发完。
//   导入方向走物模型「属性设置下发」：平台发 property/set → 本机校验 magic/ver/CRC/
//   calSane → 写进较旧的那个槽（seq+1）→ 回 set_reply → ESP.restart() 让新参数生效。
//   换机恢复就是"新板上电 → STA 连热点 → MQTT 连上 → 平台下发 → 重启"，全程不到 30 s。
//   注意：APSTA 模式下 AP 信道会跟随 STA 热点，做 M14 一类射频测试时不要开这个开关。
#if ONENET_ENABLE
static WiFiClient   g_mqttNet;
static PubSubClient g_mqtt(g_mqttNet);
static uint8_t  g_mqttUp = 0;
static uint16_t g_mqttId = 1;
static uint32_t g_mqttRetryMs = 0;
static uint32_t g_expT0Ms = 0;   // 导出计时起点（命令 'E'）
static uint8_t  g_expWait = 0;
static uint32_t g_impT0Ms = 0;   // 收到下发到写完的耗时

static const uint8_t BLOB_N = (uint8_t)sizeof(ParamBlob);

static int onenetHexVal(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

static void onenetToHex(const void *raw, char *out) {
  const uint8_t *p = (const uint8_t *)raw;
  static const char *H = "0123456789abcdef";
  for (uint8_t i = 0; i < BLOB_N; i++) {
    out[i * 2]     = H[(p[i] >> 4) & 0x0F];
    out[i * 2 + 1] = H[p[i] & 0x0F];
  }
  out[BLOB_N * 2] = 0;
}

static bool onenetFromHex(const char *hex, size_t n, void *out) {
  if (n != (size_t)BLOB_N * 2) return false;
  uint8_t *p = (uint8_t *)out;
  for (size_t i = 0; i < BLOB_N; i++) {
    int hi = onenetHexVal(hex[i * 2]), lo = onenetHexVal(hex[i * 2 + 1]);
    if (hi < 0 || lo < 0) return false;
    p[i] = (uint8_t)((hi << 4) | lo);
  }
  return true;
}

// 把外来档案写进 NVS（覆盖较旧那份）。校验不过一律拒收，绝不写脏数据。
// 参数用 void* 而不是 ParamBlob&：Arduino 自动原型插在首个函数定义之前，那时
// ParamBlob 尚未声明，写 ParamBlob& 会直接编不过（applyBlob 早就踩过这个坑）。
static bool blobAcceptable(const void *raw, const char *tag) {
  const ParamBlob &b = *(const ParamBlob *)raw;
  if (b.magic != PARAM_MAGIC || b.ver != PARAM_VERSION) {
    Serial.printf("# onenet: %s magic/ver mismatch (%08lX v%u)\n",
                  tag, (unsigned long)b.magic, (unsigned)b.ver);
    return false;
  }
  if (blobCrc(&b) != b.crc) {
    Serial.printf("# onenet: %s crc mismatch (got %04X want %04X)\n", tag, b.crc, blobCrc(&b));
    return false;
  }
  if (!calSane(&b)) { Serial.printf("# onenet: %s failed sanity check, ignored\n", tag); return false; }
  return true;
}

static bool onenetWriteBlob(void *raw) {
  ParamBlob b = *(ParamBlob *)raw;
  if (!blobAcceptable(&b, "archive")) return false;

  ParamBlob a, c;
  uint32_t sA = readSlot(PARAM_SLOT_A, &a) ? a.seq : 0;
  uint32_t sB = readSlot(PARAM_SLOT_B, &c) ? c.seq : 0;
  const char *key = (sA <= sB) ? PARAM_SLOT_A : PARAM_SLOT_B;
  b.seq = (sA > sB ? sA : sB) + 1;
  b.crc = blobCrc(&b);

  if (!g_nvs.begin(NVS_NAMESPACE, false)) { Serial.println("# onenet: nvs open failed"); return false; }
  size_t w = g_nvs.putBytes(key, &b, sizeof(b));
  g_nvs.end();
  Serial.printf("# onenet: imported -> %s seq=%lu crc=%04X (%u/%u B)\n",
                key, (unsigned long)b.seq, b.crc, (unsigned)w, (unsigned)sizeof(b));
  if (w == sizeof(b)) {
    // v0.9.33：云端下发的档案不属于任何一套命名档案，类型记 0（未归档）
    g_profType = 0;
    profileTypeStore(0);
  }
  return w == sizeof(b);
}

// v0.9.32：写某一套命名档案（p1..p4）。seq 在原有基础上 +1，便于判断新旧。
static bool onenetWriteProfile(uint8_t n, void *raw) {
  if (n < 1 || n > PROFILE_N) return false;
  char tag[10]; snprintf(tag, sizeof(tag), "cfg_p%u", (unsigned)n);
  if (!blobAcceptable(raw, tag)) return false;
  ParamBlob b = *(ParamBlob *)raw;
  ParamBlob old;
  uint32_t s = readSlot(profileKey(n), &old) ? old.seq : 0;
  b.seq = s + 1;
  b.crc = blobCrc(&b);
  if (!g_nvs.begin(NVS_NAMESPACE, false)) { Serial.println("# onenet: nvs open failed"); return false; }
  size_t w = g_nvs.putBytes(profileKey(n), &b, sizeof(b));
  g_nvs.end();
  Serial.printf("# onenet: %s -> p%u seq=%lu crc=%04X (%u/%u B)\n",
                tag, (unsigned)n, (unsigned long)b.seq, b.crc, (unsigned)w, (unsigned)sizeof(b));
  return w == sizeof(b);
}

// 导出：把当前档案打成 hex 上报到 cfg_archive
static void onenetPublishArchive() {
  ParamBlob b;
  fillBlob(&b);
  // v0.9.29 修 bug：fillBlob 从 memset 起手，crc 与 seq 都留 0。
  // 导入侧第一关就是 CRC 校验（onenetWriteBlob），导出时不算 → 云端存的是 crc=0000 的
  // 废档案，换机恢复必被拒收。12-14 实测踩到：平台属性 crc 字段为 0000，实算 0xDC30。
  ParamBlob a, c;
  uint32_t sA = readSlot(PARAM_SLOT_A, &a) ? a.seq : 0;
  uint32_t sB = readSlot(PARAM_SLOT_B, &c) ? c.seq : 0;
  // v0.9.29：本地两份槽都无效（空机/刚擦过 Flash）时不要上报。
  // 否则空机一联网就把编译期默认值推上去，覆盖掉云端那份真档案，
  // "换机恢复"当场失去恢复源。
  if (sA == 0 && sB == 0) {
    Serial.println("# onenet: no local archive yet, cloud copy kept untouched");
    if (g_expWait) g_expWait = 0;
    return;
  }
  // 本次开机是空板自动标定出来的档案（NVS 原本是空的），同样不许覆盖云端。
  // 用户若确实想把它当新基线，按一次 E 就会走下面，把 g_autoCalThisBoot 清掉。
  if (g_autoCalThisBoot) {
    Serial.println("# onenet: boot auto-calibration, cloud copy kept untouched (press E to export)");
    if (g_expWait) g_expWait = 0;
    return;
  }
  b.seq = (sA > sB ? sA : sB);
  b.crc = blobCrc(&b);
  static char hex[BLOB_N * 2 + 1];
  static char pay[384];
  onenetToHex(&b, hex);
  int n = snprintf(pay, sizeof(pay),
                   "{\"id\":\"%u\",\"version\":\"1.0\",\"params\":{\"fw_ver\":{\"value\":\"%s\"},\"cfg_type\":{\"value\":\"%s\"},\"cfg_archive\":{\"value\":\"%s\"}}}",
                   (unsigned)g_mqttId++, FW_VERSION, cfgTypeStr(), hex);
  if (n <= 0 || n >= (int)sizeof(pay)) { Serial.println("# onenet: payload overflow"); return; }
  g_expT0Ms = millis();
  g_expWait = 1;
  Serial.printf("# onenet: export start t=%lu ms, seq=%lu crc=%04X\n",
                (unsigned long)g_expT0Ms, (unsigned long)b.seq, b.crc);
  bool ok = g_mqtt.publish(ONENET_T_POST, pay);
  Serial.printf("# onenet: export %s, %d B, seq=%lu\n",
                ok ? "sent" : "FAILED", n, (unsigned long)b.seq);
  if (!ok) g_expWait = 0;
}

static void onenetReply(const char *id) {
  static char pay[128];
  snprintf(pay, sizeof(pay), "{\"id\":\"%s\",\"code\":200,\"msg\":\"success\"}", id);
  g_mqtt.publish(ONENET_T_SETREPLY, pay);
}

// v0.9.32：四套命名档案上云。串口 'F' 把 p1..p4 里**有效的**套一次全推到 cfg_p1..cfg_p4，
// 同时带上 fw_ver。空套跳过（不推 184 个 0，免得平台显示"有档案"其实没有）。
static void onenetPublishProfiles() {
  static char pay[ONENET_BUF_SIZE];
  static char hex[BLOB_N * 2 + 1];
  int n = snprintf(pay, sizeof(pay),
                   "{\"id\":\"%u\",\"version\":\"1.0\",\"params\":{\"fw_ver\":{\"value\":\"%s\"},\"cfg_type\":{\"value\":\"%s\"}",
                   (unsigned)g_mqttId++, FW_VERSION, cfgTypeStr());
  if (n <= 0 || n >= (int)sizeof(pay)) { Serial.println("# onenet: F payload start overflow"); return; }
  uint8_t cnt = 0;
  for (uint8_t i = 1; i <= PROFILE_N; i++) {
    ParamBlob b;
    if (!readSlot(profileKey(i), &b)) continue;     // 空套/坏档不推
    onenetToHex(&b, hex);
    int k = snprintf(pay + n, sizeof(pay) - (size_t)n,
                     ",\"cfg_p%u\":{\"value\":\"%s\"}", (unsigned)i, hex);
    if (k <= 0 || n + k >= (int)sizeof(pay)) { Serial.println("# onenet: F payload overflow"); return; }
    n += k;
    cnt++;
  }
  if (cnt == 0) { Serial.println("# onenet: F: no saved profile (press W first)"); return; }
  int k = snprintf(pay + n, sizeof(pay) - (size_t)n, "}}");
  if (k <= 0) return;
  n += k;
  g_expT0Ms = millis();
  g_expWait = 1;
  Serial.printf("# onenet: F export %u set(s), %d B\n", (unsigned)cnt, n);
  if (!g_mqtt.publish(ONENET_T_POST, pay)) { g_expWait = 0; Serial.println("# onenet: F export FAILED"); }
}

// v0.9.32：在 payload 里找某个键的字符串值。兼容两种形状：
//   params:{"cfg_p1":"<hex>"}  与  params:{"cfg_p1":{"value":"<hex>"}}
static bool onenetFindStr(const char *rx, const char *key, const char **out, size_t *olen) {
  char pat[24];
  snprintf(pat, sizeof(pat), "\"%s\"", key);
  const char *p = strstr(rx, pat);
  if (!p) return false;
  const char *colon = strchr(p + strlen(pat), ':');
  if (!colon) return false;
  const char *s = colon + 1;
  while (*s == ' ' || *s == '\t') s++;
  if (*s == '{') {
    const char *v = strstr(s, "\"value\"");
    if (!v) return false;
    const char *q = strchr(v + 7, '"');
    if (!q) return false;
    s = q + 1;
  } else if (*s == '"') {
    s++;
  } else {
    return false;
  }
  const char *e = strchr(s, '"');
  if (!e) return false;
  *out = s;
  *olen = (size_t)(e - s);
  return true;
}

// v0.9.35：同上，但取数字（可带引号、也可以是 {"value":123}）
static bool onenetFindNum(const char *rx, const char *key, long *out) {
  char pat[24];
  snprintf(pat, sizeof(pat), "\"%s\"", key);
  const char *p = strstr(rx, pat);
  if (!p) return false;
  const char *c = strchr(p + strlen(pat), ':');
  if (!c) return false;
  const char *s = c + 1;
  while (*s == ' ' || *s == '\t') s++;
  if (*s == '{') {
    const char *v = strstr(s, "\"value\"");
    if (!v) return false;
    const char *q = strchr(v + 7, ':');
    if (!q) return false;
    s = q + 1;
    while (*s == ' ' || *s == '\t') s++;
  }
  if (*s == '"') s++;
  if (!*s) return false;
  *out = strtol(s, NULL, 10);
  return true;
}

// v0.9.55：无符号 32 位解析（OTA 的 ota_crc/ota_size 用）。旧的 onenetFindNum 用
// strtol（32 位 long），CRC32 ≥ 0x80000000 会被钳成 LONG_MAX=0x7FFFFFFF，导致
// 合法包报 "crc xxxxxxxx!=7FFFFFFF"。这里改 strtoll（64 位）后做范围校验，兼容
// 十进制/0x 十六进制/带引号/{"value":n}，也兼容旧的 32 位补码负数写法（如 -1296222597）。
static bool onenetFindU32(const char *rx, const char *key, uint32_t *out) {
  char pat[24];
  snprintf(pat, sizeof(pat), "\"%s\"", key);
  const char *p = strstr(rx, pat);
  if (!p) return false;
  const char *c = strchr(p + strlen(pat), ':');
  if (!c) return false;
  const char *s = c + 1;
  while (*s == ' ' || *s == '\t') s++;
  if (*s == '{') {
    const char *v = strstr(s, "\"value\"");
    if (!v) return false;
    const char *q = strchr(v + 7, ':');
    if (!q) return false;
    s = q + 1;
    while (*s == ' ' || *s == '\t') s++;
  }
  if (*s == '"') s++;
  if (!*s) return false;
  char *end = NULL;
  long long v = strtoll(s, &end, 0);
  if (end == s) return false;
  if (v < -4294967295LL || v > 4294967295LL) return false;
  *out = (uint32_t)v;
  return true;
}

// ---------------- OTA 升级（v0.9.35）----------------
// 流程：云端下发 ota_url / ota_size / ota_crc（十进制或 0x 十六进制的 CRC32）→ 再下发 ota_cmd=1 触发。
//       任务里 HTTP 拉 bin → 写进**另一个** app 分区（Update 自动挑）→ 边收边算 CRC32 →
//       长度或 CRC 不对就 Update.abort()，**不切换启动分区**，老固件继续跑；
//       全对才 Update.end(true) 置启动分区并重启，重启后 fw_ver 上报新版本。
// 回退：串口 R = 把启动分区切到另一个槽再重启（换机/升级出问题时用）。
#if ONENET_ENABLE
static char g_otaUrl[256] = {0};
static uint32_t g_otaSize = 0;
static uint32_t g_otaCrc = 0;
static volatile bool g_otaReq = false;
static volatile bool g_otaRunning = false;
static long g_otaCmdVal = 0;                // v0.9.55：最近一次下发的 ota_cmd（用于属性回传）
static volatile uint8_t g_otaState = 0;     // 0 空闲 1 进行 2 成功 3 下载失败 4 长度不符 5 CRC 不符 6 镜像/写失败
static char g_otaMsg[48] = "idle";
static volatile bool g_otaDirty = false;

static void otaSetMsg(uint8_t st, const char *m) {
  g_otaState = st;
  snprintf(g_otaMsg, sizeof(g_otaMsg), "%s", m);
  g_otaDirty = true;
  Serial.printf("# ota: %s\n", m);
}

static void otaPublishState() {
  static char pay[160];
  snprintf(pay, sizeof(pay),
           "{\"id\":\"%u\",\"version\":\"1.0\",\"params\":{\"ota_state\":{\"value\":\"%s\"}}}",
           (unsigned)g_mqttId++, g_otaMsg);
  g_mqtt.publish(ONENET_T_POST, pay);
}

// v0.9.55：OTA 元信息回传。之前 ota_url/ota_size/ota_crc/ota_cmd 只在串口打印、
// 从不 publish，平台属性快照里一直是空的（控制台显示 undefined）。收到元信息时
// 把当前值一并上报，让平台侧能看到实际下发的参数。
static void otaPublishMeta(long cmdVal) {
  static char pay[512];
  int n = snprintf(pay, sizeof(pay),
                   "{\"id\":\"%u\",\"version\":\"1.0\",\"params\":{\"ota_url\":{\"value\":\"%s\"},\"ota_size\":{\"value\":%lu},\"ota_crc\":{\"value\":\"%lu\"},\"ota_cmd\":{\"value\":%ld}}}",
                   (unsigned)g_mqttId++, g_otaUrl, (unsigned long)g_otaSize,
                   (unsigned long)g_otaCrc, cmdVal);
  if (n <= 0 || n >= (int)sizeof(pay)) { Serial.println("# onenet: ota meta payload overflow"); return; }
  g_mqtt.publish(ONENET_T_POST, pay);
}

static void otaTask(void *arg) {
  (void)arg;
  g_otaRunning = true;
  otaSetMsg(1, "downloading");
  if (!g_otaUrl[0]) { otaSetMsg(3, "no url"); goto done; }
  {
    HTTPClient http;
    http.setTimeout(20000);
    if (!http.begin(g_otaUrl)) { otaSetMsg(3, "http begin fail"); goto done; }
    int code = http.GET();
    if (code != 200) {
      char m[40]; snprintf(m, sizeof(m), "http %d", code);
      otaSetMsg(3, m); http.end(); goto done;
    }
    int len = http.getSize();
    uint32_t expect = g_otaSize ? g_otaSize : (uint32_t)len;
    if (expect == 0 || (len > 0 && (uint32_t)len != expect)) {
      char m[40]; snprintf(m, sizeof(m), "size %ld != %lu", (long)len, (unsigned long)expect);
      otaSetMsg(4, m); http.end(); goto done;
    }
    if (!Update.begin(expect)) {
      char m[40]; snprintf(m, sizeof(m), "begin err=%u", (unsigned)Update.getError());
      otaSetMsg(6, m); http.end(); goto done;
    }
    WiFiClient *st = http.getStreamPtr();
    uint32_t crc = 0, got = 0;
    uint8_t buf[1024];
    while (got < expect) {
      size_t avail = st->available();
      if (!avail) {
        if (!http.connected()) break;
        vTaskDelay(pdMS_TO_TICKS(5));
        continue;
      }
      size_t want = expect - got;
      if (want > sizeof(buf)) want = sizeof(buf);
      if (avail < want) want = avail;
      int n = st->readBytes(buf, want);
      if (n <= 0) break;
      if (Update.write(buf, (size_t)n) != (size_t)n) { otaSetMsg(6, "write fail"); break; }
      crc = esp_rom_crc32_le(crc, buf, (uint32_t)n);
      got += (uint32_t)n;
    }
    http.end();
    if (got != expect) {
      Update.abort();
      char m[40]; snprintf(m, sizeof(m), "short %lu/%lu", (unsigned long)got, (unsigned long)expect);
      otaSetMsg(4, m); goto done;
    }
    if (g_otaCrc && crc != g_otaCrc) {
      Update.abort();     // 关键：不切换分区，老固件继续跑
      char m[40]; snprintf(m, sizeof(m), "crc %08lX!=%08lX", (unsigned long)crc, (unsigned long)g_otaCrc);
      otaSetMsg(5, m); goto done;
    }
    if (!Update.end(true)) {
      char m[40]; snprintf(m, sizeof(m), "end err=%u", (unsigned)Update.getError());
      Update.abort(); otaSetMsg(6, m); goto done;
    }
  }
  otaSetMsg(2, "ok, rebooting");
  vTaskDelay(pdMS_TO_TICKS(1500));   // 给 ota_state 上报留时间
  ESP.restart();

done:
  g_otaRunning = false;
  g_otaReq = false;
  vTaskDelete(NULL);
}
#endif  // ONENET_ENABLE

// 收到属性设置下发：抓 cfg_archive 的 value（hex），写 NVS 后重启
static void onenetOnMessage(char *topic, uint8_t *pl, unsigned int len) {
  static char rx[1200];   // v0.9.32：四套一起下发约 900 B，384 不够
  if (len >= sizeof(rx)) len = sizeof(rx) - 1;
  memcpy(rx, pl, len);
  rx[len] = 0;

  // v0.9.29：属性上报回执 = 导出耗时的第二个时间点（平台侧确认收到）
  if (strstr(topic, "property/post/reply")) {
    if (g_expWait) {
      g_expWait = 0;
      Serial.printf("# onenet: export ack in %lu ms (%s)\n",
                    (unsigned long)(millis() - g_expT0Ms), rx);
    }
    return;
  }

  Serial.printf("# onenet: rx %s (%u B) t=%lu ms\n", topic, len, (unsigned long)millis());

  // v0.9.32：一次下发可以同时带 cfg_archive 与 cfg_p1..cfg_p4（换机恢复时四种玩法一起回来）。
  // 逐键解析、逐个校验；任何一个不合法只跳过它，不影响其它键。
  char id[16] = "1";
  char *ip = strstr(rx, "\"id\":\"");
  if (ip) {
    ip += 6;
    size_t k = 0;
    while (ip[k] && ip[k] != '"' && k < sizeof(id) - 1) { id[k] = ip[k]; k++; }
    id[k] = 0;
  }

  bool any = false, needRestart = false, sawOta = false;
  const char *s = NULL;
  size_t hn = 0;
  ParamBlob b;

  if (onenetFindStr(rx, "cfg_archive", &s, &hn)) {
    if (!onenetFromHex(s, hn, &b)) {
      Serial.printf("# onenet: cfg_archive hex length %d != %d, ignored\n", (int)hn, (int)BLOB_N * 2);
    } else if (onenetWriteBlob(&b)) {
      any = true;
      needRestart = true;   // A/B 换了必须重启才生效
    }
  }
  for (uint8_t i = 1; i <= PROFILE_N; i++) {
    char key[12];
    snprintf(key, sizeof(key), "cfg_p%u", (unsigned)i);
    if (!onenetFindStr(rx, key, &s, &hn)) continue;
    if (!onenetFromHex(s, hn, &b)) {
      Serial.printf("# onenet: %s hex length %d != %d, ignored\n", key, (int)hn, (int)BLOB_N * 2);
      continue;
    }
    if (onenetWriteProfile(i, &b)) any = true;
  }

  // v0.9.35：OTA 元信息。顺序无所谓，但只有 ota_cmd=1 那一下才真开始下载。
  if (onenetFindStr(rx, "ota_url", &s, &hn)) {
    size_t k = hn < sizeof(g_otaUrl) - 1 ? hn : sizeof(g_otaUrl) - 1;
    if (k > 0) { memcpy(g_otaUrl, s, k); g_otaUrl[k] = 0; sawOta = true; }
    Serial.printf("# onenet: ota_url=%s\n", g_otaUrl);
  }
  long v = 0;
  uint32_t uv = 0;
  if (onenetFindU32(rx, "ota_size", &uv)) { g_otaSize = uv; sawOta = true; Serial.printf("# onenet: ota_size=%lu\n", (unsigned long)g_otaSize); }
  if (onenetFindU32(rx, "ota_crc", &uv)) { g_otaCrc = uv; sawOta = true; Serial.printf("# onenet: ota_crc=%08lX\n", (unsigned long)g_otaCrc); }
  long cmdVal = g_otaCmdVal;
  if (onenetFindNum(rx, "ota_cmd", &v)) {
    sawOta = true;
    g_otaCmdVal = v;
    cmdVal = v;
    if (v == 1) {
      if (g_otaRunning) { Serial.println("# ota: busy, ignored"); }
      else { g_otaReq = true; Serial.printf("# ota: requested, %lu B from %s\n", (unsigned long)g_otaSize, g_otaUrl); }
    }
  }
  if (sawOta) {
    any = true;
    otaPublishMeta(cmdVal);   // v0.9.55：回传 ota_url/size/crc/cmd，平台属性快照不再空
  }

  if (!any) { Serial.println("# onenet: nothing applicable in payload, ignored"); return; }

  onenetReply(id);
  if (needRestart) {
    Serial.printf("# onenet: import done in %lu ms, restarting to apply\n",
                  (unsigned long)(millis() - g_impT0Ms));
    delay(500);   // 给 set_reply 留出发送时间，太短平台会判"dev replied but timeout"
    ESP.restart();
  } else {
    Serial.println("# onenet: profile(s) stored, current set untouched (use 1..4 to switch)");
  }
}

static void onenetBegin() {
  g_mqtt.setServer(ONENET_HOST, ONENET_PORT);
  g_mqtt.setCallback(onenetOnMessage);
  g_mqtt.setBufferSize(ONENET_BUF_SIZE);
  g_mqtt.setKeepAlive(30);
  // 从纯 AP 升到 APSTA：AP 照旧给上位机用，STA 用来上公网。AP 信道会跟随热点。
  WiFi.mode(WIFI_AP_STA);
  WiFi.begin(ONENET_STA_SSID, ONENET_STA_PASS);
  Serial.printf("# onenet: sta=\"%s\" begin (AP 信道跟随热点)\n", ONENET_STA_SSID);
}

static void onenetLoop(uint32_t nowMs) {
  if (WiFi.status() != WL_CONNECTED) {
    if (g_mqttUp) { g_mqttUp = 0; Serial.println("# onenet: wifi lost"); }
    return;
  }
  if (!g_mqtt.connected()) {
    if (g_mqttUp) { g_mqttUp = 0; Serial.println("# onenet: mqtt lost"); }
    if (nowMs - g_mqttRetryMs < ONENET_RETRY_MS) return;
    g_mqttRetryMs = nowMs;
    Serial.printf("# onenet: connecting %s:%d ...\n", ONENET_HOST, ONENET_PORT);
    if (g_mqtt.connect(ONENET_DEVID, ONENET_USER, ONENET_PASS)) {
      g_mqttUp = 1;
      g_mqtt.subscribe(ONENET_T_SET);
      g_mqtt.subscribe(ONENET_T_POSTREPLY);
      Serial.printf("# onenet: ok, ip=%s, t=%lu ms, sub=%s\n",
                    WiFi.localIP().toString().c_str(), (unsigned long)millis(), ONENET_T_SET);
      onenetPublishArchive();   // 一上来就把最新档案推上去
    } else {
      Serial.printf("# onenet: connect failed rc=%d\n", g_mqtt.state());
    }
    return;
  }
  if (g_expWait && nowMs - g_expT0Ms > 5000) {
    g_expWait = 0;
    Serial.println("# onenet: export ack timeout (>5000 ms)");
  }
  g_mqtt.loop();

  // v0.9.35：OTA 状态变了就上报（在 loop 里发，PubSubClient 不是线程安全的）
  if (g_otaDirty) { g_otaDirty = false; otaPublishState(); }
  // 收到 ota_cmd=1 就起一个独立任务去下载，别把主循环卡死（采样还在 200 Hz 跑）
  if (g_otaReq && !g_otaRunning) {
    if (xTaskCreatePinnedToCore(otaTask, "ota", 8192, NULL, 1, NULL, 0) != pdPASS)
      Serial.println("# ota: task create failed");
  }
}
#endif  // ONENET_ENABLE

// ---------------- 纯 AP 本地 HTTP OTA（v0.9.50，手机 App 固件升级） ----------------
// 仅 ONENET_ENABLE=0 编译：OneNET 固件继续走云端属性 OTA，避免两套 HTTP 栈叠加挤爆 RAM/Flash。
// 接口：
//   GET  /api/ota/status  → {"version","state","got","size","crc32"}
//   POST /api/ota?size=<字节>&crc32=<十进制CRC32>  multipart/form-data（文件字段名 firmware）
// 流程：上传回调分块 Update.write() 并累计 CRC32 → 最后请求处理函数先比对长度与 CRC32，
//       全对才 Update.end(true) 置启动分区并延迟重启；任何一项不符 Update.abort()，旧固件继续跑。
#if !ONENET_ENABLE
static WebServer g_http(AP_OTA_PORT);
static bool g_apOtaActive = false;
static bool g_apOtaOk = false;
static uint32_t g_apOtaGot = 0;
static uint32_t g_apOtaExpected = 0;
static uint32_t g_apOtaCrc = 0;
static uint32_t g_apOtaExpectedCrc = 0;
static uint32_t g_apOtaRebootAt = 0;
static char g_apOtaMsg[48] = "idle";

static void apOtaSendResult(int code, bool ok, const char *msg) {
  char pay[192];
  snprintf(pay, sizeof(pay),
           "{\"ok\":%s,\"version\":\"%s\",\"state\":\"%s\",\"got\":%lu,\"size\":%lu,\"crc32\":%lu}",
           ok ? "true" : "false", FW_VERSION, msg,
           (unsigned long)g_apOtaGot, (unsigned long)g_apOtaExpected, (unsigned long)g_apOtaCrc);
  g_http.send(code, "application/json", pay);
}

static void apOtaStatus() {
  apOtaSendResult(200, g_apOtaOk, g_apOtaMsg);
}

static void apOtaUpload() {
  HTTPUpload &up = g_http.upload();
  if (up.status == UPLOAD_FILE_START) {
    g_apOtaActive = true;
    g_apOtaOk = false;
    g_apOtaGot = 0;
    g_apOtaCrc = 0;
    g_apOtaExpected = g_http.hasArg("size") ? (uint32_t)strtoul(g_http.arg("size").c_str(), NULL, 10) : 0;
    g_apOtaExpectedCrc = g_http.hasArg("crc32") ? (uint32_t)strtoul(g_http.arg("crc32").c_str(), NULL, 10) : 0;
    snprintf(g_apOtaMsg, sizeof(g_apOtaMsg), "uploading");
    Serial.printf("# ota(ap): start name=%s size=%lu crc=%08lX\n",
                  up.filename.c_str(), (unsigned long)g_apOtaExpected, (unsigned long)g_apOtaExpectedCrc);
    if (!Update.begin(g_apOtaExpected ? g_apOtaExpected : UPDATE_SIZE_UNKNOWN)) {
      snprintf(g_apOtaMsg, sizeof(g_apOtaMsg), "begin err=%u", (unsigned)Update.getError());
      Serial.printf("# ota(ap): %s\n", g_apOtaMsg);
    }
  } else if (up.status == UPLOAD_FILE_WRITE) {
    if (!g_apOtaActive || Update.hasError()) return;
    if (up.currentSize == 0) return;
    if (Update.write(up.buf, up.currentSize) != up.currentSize) {
      snprintf(g_apOtaMsg, sizeof(g_apOtaMsg), "write err=%u", (unsigned)Update.getError());
      Serial.printf("# ota(ap): %s at %lu\n", g_apOtaMsg, (unsigned long)g_apOtaGot);
      return;
    }
    g_apOtaCrc = esp_rom_crc32_le(g_apOtaCrc, up.buf, up.currentSize);
    g_apOtaGot += (uint32_t)up.currentSize;
  } else if (up.status == UPLOAD_FILE_END) {
    if (g_apOtaActive && !Update.hasError())
      snprintf(g_apOtaMsg, sizeof(g_apOtaMsg), "uploaded");
    Serial.printf("# ota(ap): upload end got=%lu crc=%08lX\n",
                  (unsigned long)g_apOtaGot, (unsigned long)g_apOtaCrc);
  } else if (up.status == UPLOAD_FILE_ABORTED) {
    Update.abort();
    g_apOtaActive = false;
    snprintf(g_apOtaMsg, sizeof(g_apOtaMsg), "aborted");
    Serial.println("# ota(ap): upload aborted");
  }
}

static void apOtaFinal() {
  if (!g_apOtaActive || g_apOtaGot == 0) {
    snprintf(g_apOtaMsg, sizeof(g_apOtaMsg), "no firmware uploaded");
    apOtaSendResult(400, false, g_apOtaMsg);
    return;
  }
  if (Update.hasError()) {
    char m[48];
    snprintf(m, sizeof(m), "%s", g_apOtaMsg);
    Update.abort();
    g_apOtaActive = false;
    apOtaSendResult(400, false, m);
    return;
  }
  if (g_apOtaExpected && g_apOtaGot != g_apOtaExpected) {
    snprintf(g_apOtaMsg, sizeof(g_apOtaMsg), "size %lu != %lu", (unsigned long)g_apOtaGot, (unsigned long)g_apOtaExpected);
    Update.abort();
    g_apOtaActive = false;
    Serial.printf("# ota(ap): %s\n", g_apOtaMsg);
    apOtaSendResult(400, false, g_apOtaMsg);
    return;
  }
  if (g_apOtaExpectedCrc && g_apOtaCrc != g_apOtaExpectedCrc) {
    snprintf(g_apOtaMsg, sizeof(g_apOtaMsg), "crc %08lX != %08lX",
             (unsigned long)g_apOtaCrc, (unsigned long)g_apOtaExpectedCrc);
    Update.abort();
    g_apOtaActive = false;
    Serial.printf("# ota(ap): %s\n", g_apOtaMsg);
    apOtaSendResult(400, false, g_apOtaMsg);
    return;
  }
  if (!Update.end(true)) {
    snprintf(g_apOtaMsg, sizeof(g_apOtaMsg), "end err=%u", (unsigned)Update.getError());
    Update.abort();
    g_apOtaActive = false;
    Serial.printf("# ota(ap): %s\n", g_apOtaMsg);
    apOtaSendResult(500, false, g_apOtaMsg);
    return;
  }
  g_apOtaActive = false;
  g_apOtaOk = true;
  snprintf(g_apOtaMsg, sizeof(g_apOtaMsg), "ok, rebooting");
  g_apOtaRebootAt = millis() + 1500;
  Serial.printf("# ota(ap): ok, got=%lu crc=%08lX, rebooting\n",
                (unsigned long)g_apOtaGot, (unsigned long)g_apOtaCrc);
  apOtaSendResult(200, true, g_apOtaMsg);
}

static void apOtaBegin() {
  g_http.on("/api/ota/status", HTTP_GET, apOtaStatus);
  g_http.on("/api/ota", HTTP_POST, apOtaFinal, apOtaUpload);
  g_http.onNotFound([]() {
    g_http.send(404, "application/json", "{\"ok\":false,\"error\":\"not found\"}");
  });
  g_http.begin();
  Serial.printf("# ota(ap): http server on :%d (POST /api/ota)\n", AP_OTA_PORT);
}

static void apOtaLoop() {
  g_http.handleClient();
  if (g_apOtaRebootAt && (int32_t)(millis() - g_apOtaRebootAt) >= 0) {
    g_apOtaRebootAt = 0;
    delay(50);
    ESP.restart();
  }
}
#endif  // !ONENET_ENABLE

#if HID_ENABLE
// v0.9.58：HID 手柄报告独立任务。
//   为什么不再写在 loop() 里：v0.9.57 的 5 ms 相位累加节拍放在 loop()，有两处会被拖慢——
//   ① Gamepad.send() -> USBHID::SendReport() 会取信号量同步等 tud_hid_report_complete_cb()
//      （最长 100 ms），等于每发一帧都要等主机把上一帧取走；
//   ② loop() 还要跑 Wi-Fi/UDP/串口打印/漂移检测，一卡就错过 5 ms 拍；且每次循环只补发一帧，
//      相位累加追不回来。USBPcap 抓包（20261223-v0957-push-usbpcap.pcapng）实测主机侧
//      只有约 88 条/s、间隔 P50 10 ms，而报告描述符 bInterval=1 ms、主机完全收得下 200 Hz。
//   做法：独立任务用 vTaskDelayUntil 固定 5 ms 周期；发送前判 tud_mounted() 且
//   tud_hid_n_ready(0)，直接调 tud_hid_n_report()（USBHID::SendReport 内部就是这一句，
//   前面多了互斥量和完成回调等待）——非阻塞，这一拍端点忙就跳过，等下一拍，不排队补发。
//   报文内容与顺序完全沿用 Gamepad.send(nx,ny,nz,nrz,nt,0,HAT_CENTER,btns)。
static void hidTask(void *arg) {
  (void)arg;
  TickType_t lastWake = xTaskGetTickCount();
  int8_t hx = 0, hy = 0, hz = 0, hrz = 0, htrig = 0;
  uint32_t hBtn = 0;
  uint32_t tLastHid = 0;
  bool hidSent = false;
  // 临时诊断计数（v0.9.58 节拍排查；确认 200 Hz 后移除）
  uint32_t dbgWin = millis(), dbgTick = 0, dbgDue = 0, dbgBusy = 0, dbgSent = 0;
  uint32_t dbgWaitUs = 0, dbgWaitMax = 0;
  for (;;) {
    vTaskDelayUntil(&lastWake, pdMS_TO_TICKS(HID_PERIOD_US / 1000));   // 5 ms / 200 Hz
    dbgTick++;
    if (g_outMode == OUT_UDP) continue;   // 仅调试流模式不碰 HID（与 v0.9.57 guard 一致）
    SampleRec hs;
    if (!copyLatestSample(&hs)) continue;
    int8_t nx = js_to_hid(hs.x, JS_AXIS_FULL);
    int8_t ny = js_to_hid(hs.y, JS_AXIS_FULL);
    int8_t nz = js_to_hid(hs.x2, JS_AXIS_FULL);
    int8_t nrz = js_to_hid(hs.y2, JS_AXIS_FULL);
    int8_t nt = js_to_hid(hs.trig, TRIGGER_FULL);
    // v0.9.58：扳机 HID 死区。V-6 待机段 rx 在 −9..+11 计数抖动（−1/0 最多），
    //   原先 changed 不看死区，静止时每隔几拍就"变化即发"，把 100 ms 心跳打碎。
    //   只对 HID 上报值归零，不影响 UDP 原始 trig（仍是滤波原值）。
    if (nt > -HID_TRIG_DEADBAND && nt < HID_TRIG_DEADBAND) nt = 0;
    // v0.9.58：摇杆轴 HID 小信号死区（待机 ±2—3 计数抖动会破坏 10 Hz 心跳）
    int ax = nx < 0 ? -nx : nx;
    int ay = ny < 0 ? -ny : ny;
    int az = nz < 0 ? -nz : nz;
    int arz = nrz < 0 ? -nrz : nrz;
    if (ax < HID_AXIS_DEADBAND) nx = 0;
    if (ay < HID_AXIS_DEADBAND) ny = 0;
    if (az < HID_AXIS_DEADBAND) nz = 0;
    if (arz < HID_AXIS_DEADBAND) nrz = 0;
    int amax = ax > ay ? ax : ay;
    if (az > amax) amax = az;
    if (arz > amax) amax = arz;
    // 按键映射与宏仍由 kmApplyHid 在 HID 侧执行（未下发过时恒等映射）
    uint32_t btns = kmApplyHid(hs.buttons, millis());

    bool changed = (nx != hx) || (ny != hy) || (nz != hz) || (nrz != hrz) || (nt != htrig) || (btns != hBtn);
    // v0.9.58：使用中（推杆/扳机/按键）每拍都发，不再等 changed：实机 hidq 证明端点总是 ready（busy=0），
    //   之前只有 60—90 条/s 是因为稳态保持时 changed 大多为 false、满拍被"去重"掉了。
    bool active = (amax >= HID_STREAM_TH) || (nt != 0) || (btns != 0);
    uint32_t nowMs = millis();
    bool due = !hidSent || changed || active || (nowMs - tLastHid) >= HID_HEARTBEAT_MS;
    if (due && tud_mounted()) {
      dbgDue++;
      // v0.9.58 节拍修复：上一笔尚未完成时，在本拍内以 100 us 粒度小窗轮询就绪，
      //   最多等 1500 us，而不是直接丢掉整拍变成 10/15/20 ms 间隔。
      uint32_t w0 = (uint32_t)micros();
      bool ok = tud_hid_n_ready(0);
      while (!ok && (uint32_t)(micros() - w0) < 1500u) {
        delayMicroseconds(100);
        ok = tud_hid_n_ready(0);
      }
      uint32_t waited = (uint32_t)(micros() - w0);
      dbgWaitUs += waited;
      if (waited > dbgWaitMax) dbgWaitMax = waited;
      if (!ok) dbgBusy++;
      if (ok) {
        hid_gamepad_report_t rep;
        rep.x = nx;
        rep.y = ny;
        rep.z = nz;
        rep.rz = nrz;
        rep.rx = nt;
        rep.ry = 0;
        rep.hat = HAT_CENTER;
        rep.buttons = btns;
        if (tud_hid_n_report(0, HID_REPORT_ID_GAMEPAD, &rep, sizeof(rep))) {
          hx = nx;
          hy = ny;
          hz = nz;
          hrz = nrz;
          htrig = nt;
          hBtn = btns;
          tLastHid = nowMs;
          hidSent = true;
          dbgSent++;
          // v0.9.57/v0.9.58：HID 侧 M11 埋点结算（口径：去抖后采样时刻 → 报告入 USB 端点/发送成功）
          if (g_hkeyPend) {
            uint32_t hd = (uint32_t)micros() - g_hkeyEdgeUs;
            g_hkeyN++;
            g_hkeySumUs += hd;
            if (hd > g_hkeyMaxUs) g_hkeyMaxUs = hd;
            g_hkeyLastUs = hd;
            g_hkeyPend = 0;
            if (g_keyLog) {
              Serial.printf("# hkey=%.2f ms btn=%u\r\n", hd / 1000.0f, (unsigned)hs.buttons);
            }
          }
        }
      }
    }
    uint32_t nw = millis();
    if ((uint32_t)(nw - dbgWin) >= 1000u) {
      Serial.printf("# hidq tick=%lu due=%lu busy=%lu sent=%lu wait_avg=%lu us wait_max=%lu us\r\n",
                    (unsigned long)dbgTick, (unsigned long)dbgDue, (unsigned long)dbgBusy,
                    (unsigned long)dbgSent, (unsigned long)(dbgDue ? dbgWaitUs / dbgDue : 0),
                    (unsigned long)dbgWaitMax);
      dbgWin = nw; dbgTick = dbgDue = dbgBusy = dbgSent = dbgWaitUs = dbgWaitMax = 0;
    }
  }
}
#endif  // HID_ENABLE

void setup() {
  // USB 复合设备：先注册各功能，最后再 USB.begin() 统一启动（官方 CompositeDevice 示例的顺序）。
  // 注意两件事，别再被绕进去（2026-12-14 踩了一晚）：
  //   ① CDC 接口是在 USBCDC 的**构造函数**里注册的，跟这里的先后顺序无关；
  //   ② 真正决定能不能出 COM 口的是板卡选项，本项目必须是
  //        USB Mode = "USB-OTG (TinyUSB)"   ← hwcdc（硬件 CDC+JTAG）模式下 HID 手柄根本不存在
  //        USB CDC On Boot = "Enabled"
  //      选成 USBMode=hwcdc 时，枚举出来的既不是手柄也不是我们要的 CDC。
  Gamepad.begin();
  Serial.begin(115200);
  USB.begin();
  delay(300);
#if HID_ENABLE
  // v0.9.58：HID 发送任务（core 1，优先级 4，高于 loop 的 1；固定 5 ms 周期）
  if (xTaskCreatePinnedToCore(hidTask, "hid", 4096, nullptr, 4, nullptr, 1) != pdPASS) {
    Serial.println("# hid: task create failed");
  }
#endif

  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);
  // 注：core 3.3.10（ESP32-S3）没有 analogSetClockDiv()，ADC 采样窗口无法从这一层加长。
  // 高阻源（10 kΩ 电位器）串扰的下一步只能走硬件：ADC 引脚对 GND 并 100 nF。
  pinMode(PIN_BTN_A, INPUT_PULLUP);
  pinMode(PIN_BTN_B, INPUT_PULLUP);
  pinMode(PIN_BTN_C, INPUT_PULLUP);

  // 处理参数：满量程、死区、映射曲线、扳机定义
  // adc_max_mv 必须填 ADC_SAT_MV（11 dB 实测饱和约 3100），不能填 ADC_MAX_MV(3300)：
  // 填 3300 会让正向行程被低估，摇杆推到边只输出 87.7% 且上下不对称。
  g_cfg.adc_min_mv = (float)ADC_MIN_MV;
  g_cfg.adc_max_mv = (float)ADC_SAT_MV;
  g_cfg.center_ref_mv = (float)JOY_CENTER_REF_MV;
  g_cfg.joy_deadzone_mv = DEADZONE_MV;
  g_cfg.curve_knee_norm = CURVE_KNEE_NORM;
  g_cfg.curve_low_gain = CURVE_LOW_GAIN;
  g_cfg.trig_dead_mv = TRIGGER_DEAD_MV;
  g_cfg.trig_full = (float)TRIGGER_FULL;
  g_cfg.trig_curve = TRIGGER_CURVE;
  g_cfg.trig_invert = TRIGGER_INVERT;
  g_cfg.axis_inv = JS_AXIS_INV_MASK;

  // 极值先退回标称 ADC 量程；c 键标定时会被实测端点覆盖。
  // 必须放在 loadParams() 之前：loadParams 用这里当前值作 getFloat 的缺省参数，
  // 顺序反了就会拿 0 当默认值，跨度算成 0，整根轴变成没有死区的满量程跳变。
  for (int i = 0; i < 4; i++) {
    g_cfg.ax_min_mv[i] = (float)ADC_MIN_MV;
    g_cfg.ax_max_mv[i] = (float)ADC_SAT_MV;
  }

  g_cal.trig_center_mv = TRIGGER_CENTER_MV;
  g_cal.trig_span_pos_mv = (float)TRIGGER_SPAN_MV;
  g_cal.trig_span_neg_mv = (float)TRIGGER_SPAN_NEG_MV;

  g_alpha = js_alpha_from_tau(FILTER_TAU_MS, (float)SAMPLE_HZ);

  // 参数加载（任务书 1(7)）：有 NVS 就用上次保存的校准值，没有才现场标。
  // 顺序很重要：必须先 loadParams()，再决定要不要做上电平均；
  // 反过来就会每次开机都用"当前姿态"覆盖已存的中位 —— 摇杆若不在中位，
  // 校准值当场作废，表现为松手就跑。
  bool haveCal = loadParams();
  // 四套档案：上电只恢复"上次用第几套"的号码，参数本身来自上面的 A/B，
  // 所以 p1..p4 全空也不影响开机
  profileRestoreIdx();
  profileTypeRestore();   // v0.9.33：上次生效档案"是哪一套"，用于云端 cfg_type
  kmLoad();               // v0.9.54：按键映射/宏（无 NVS 记录时为恒等映射 A→A B→B C→C）
  Serial.printf("# prof: active=%u of %d type=%s (串口 1..4 切换 / W 存入当前套 / P 列清单)\r\n",
                (unsigned)g_profIdx, PROFILE_N, cfgTypeStr());
  if (!haveCal) {
    // 首次上电：取 20 次平均作中位初值，避免上电瞬间抖动带偏
    float sx = 0, sy = 0, sx2 = 0, sy2 = 0;
    for (int i = 0; i < 20; i++) {
      sx += readMvStable(PIN_JOY_X);
      sy += readMvStable(PIN_JOY_Y);
      sx2 += readMvStable(PIN_JOY2_X);
      sy2 += readMvStable(PIN_JOY2_Y);
      delay(5);
    }
    g_cal.off_x = sx / 20.0f;
    g_cal.off_y = sy / 20.0f;
    g_cal.off_x2 = sx2 / 20.0f;
    g_cal.off_y2 = sy2 / 20.0f;
    g_cal.trig_center_mv = readMvStable(PIN_TRIGGER);
    saveParams();  // 首次标定直接落盘，下次开机就不必再标
    g_autoCalThisBoot = true;  // 标记：本次开机是"空板自动标定"，别拿它覆盖云端备份
    g_profType = 0;            // v0.9.33：空板标出来的档案不属于任何一套 → 未归档
    profileTypeStore(0);
  }
  // v0.9.26：把"本次上电生效的中位"固化为漂移检测基准，并清空跟踪量
  zeroBaseSnapshot();

  // v0.9.45：首次升级/新板把四套差异化预设写入 NVS；若当前选中套也被刷新，
  // 立刻把对应预设灌进运行时并写回 A/B，避免 App 显示仍是旧的 120mV/HID 测试值。
  if (profileSeedDefaultsIfNeeded()) {
    ParamBlob pb;
    if (readSlot(profileKey(g_profIdx), &pb)) {
      applyBlob(&pb, false);
      saveParams();
      if (haveCal) {
        g_profType = g_profIdx;
        profileTypeStore(g_profType);
      }
      Serial.printf("# prof: preset %u applied (dz=%.0f knee=%.2f gain=%.2f mode=%d)\r\n",
                    (unsigned)g_profIdx, (double)g_cfg.joy_deadzone_mv,
                    (double)g_cfg.curve_knee_norm, (double)g_cfg.curve_low_gain,
                    (int)g_outMode);
    }
  }

  // 滤波器直接停在当前姿态，避免上电从 0 爬升（否则前 100 ms 轴值是假的）
  float raw0[6];
  raw0[0] = g_cal.off_x;
  raw0[1] = g_cal.off_y;
  raw0[2] = g_cal.off_x2;
  raw0[3] = g_cal.off_y2;
  raw0[4] = readMvStable(PIN_TRIGGER);
  raw0[5] = readMvStable(PIN_VBAT);
  js_filter_reset(&g_filt, raw0);

  // 单次采样耗时实测（给"5 ms 周期内是否够用"提供数字，不靠估算）
  // 注意：这里必须和实时采样用同一个读法（readMvStable），否则统计值会偏小 3 倍
  uint32_t t0 = micros();
  const int N = 70;
  for (int i = 0; i < N; i++) {
    (void)readMvStable(PIN_JOY_X);
    (void)readMvStable(PIN_JOY_Y);
    (void)readMvStable(PIN_JOY2_X);
    (void)readMvStable(PIN_JOY2_Y);
    (void)readMvStable(PIN_TRIGGER);
    (void)readMvStable(PIN_VBAT);
  }
  uint32_t cost = (micros() - t0) / N;
  g_sampleCost = cost;

  // 采样定时器：周期 1e6 / SAMPLE_HZ 微秒
  esp_timer_create_args_t targs = {};
  targs.callback = &onSampleTimer;
  targs.arg = nullptr;
  targs.name = "dwgc_sampler";
  targs.dispatch_method = ESP_TIMER_TASK;
  targs.skip_unhandled_events = false;
  esp_timer_handle_t timer = nullptr;
  esp_timer_create(&targs, &timer);
  esp_timer_start_periodic(timer, 1000000ULL / SAMPLE_HZ);

  // 热点模式：本机开 AP，上位机连上后固定 IP，避免依赖路由器
  //
  // 发射功率保持 ESP32-S3 默认满功率（约 20 dBm），不做限功率。
  // 2026-12-05 曾把 `softAP` 之前每 0.8 s 一次的 `rst:0x1 (POWERON)` 归因于
  // Wi-Fi 起振峰值（约 350 mA）把板载 3V3 稳压器顶进过流保护，并加过
  // `setTxPower(WIFI_POWER_11dBm)` 做兜底。2026-12-07 用 `firmware/WifiDiag`
  // （RTC 启动计数 + WiFi/IP 事件回调 + 功率回读）复测：20 dBm 满功率、电脑 USB 口
  // 供电连跑 10 min 30 s，boot# 恒为 1、零复位，客户端 STA JOIN → DHCP OK 192.168.4.2
  // → rssi=-37 dBm 全通，说明稳压器余量足够，原归因不成立，故撤掉限功率。
  // 如果以后在某个特定电源/线材上再观察到复位，按下面顺序恢复（顺序不能颠倒，
  // 驱动没起来时 setTxPower 无效）：
  //   WiFi.mode(WIFI_AP);
  //   WiFi.setTxPower(WIFI_POWER_11dBm);   // 峰值约从 350 mA 降到 200 mA
  //   WiFi.softAP(WIFI_SSID, WIFI_PASS);
  //
  // 链路余量核算（M12–M14 的 5 m 指标）：2.4 GHz 自由空间损耗
  // 20log10(2400MHz)+20log10(5m)-147.55 ≈ 66 dB；20 dBm 发射配 -90 dBm 接收灵敏度
  // 约 44 dB 余量（11 dBm 时约 35 dB），多径与人体遮挡各按 10 dB 扣都够。
  // v0.9.6：先关持久化再开热点。
  // SSID/密码是编译期常量，不需要跨重启保存；而 Wi-Fi 配置默认写 NVS
  // （esp_wifi_set_storage 默认 WIFI_STORAGE_FLASH），一旦写入时掉电就会留下半写状态，
  // 之后可能"softAP=1 但一个信标都发不出来"。置 false 等价 WIFI_STORAGE_RAM，
  // 驱动从此只把配置放内存。必须在 WiFi.mode() 之前调用（core 在首次 mode() 时才 init）。
  WiFi.persistent(false);
  WiFi.mode(WIFI_AP);
  // v0.9.52：按用户 12-20 拍板撤掉 11 dBm 限功率，恢复 ESP32-S3 默认满功率（约 20 dBm）。
  // 12-16 曾因与手机充电共用 USB 根集线器、20 dBm 峰值约 350 mA 拉塌 5 V 而临时限到 11 dBm；
  // 现口径为交付固件不保留 11 dBm。若弱电源上再出现 softAP=1 不发信标，先换独立 USB 口/供电，
  // 仍复现再按上方顺序临时加 setTxPower(WIFI_POWER_11dBm) 排查。
  bool apOk = WiFi.softAP(WIFI_SSID, WIFI_PASS, WIFI_CHANNEL, 0, WIFI_MAX_CONN);  // v0.9.4：返回值必须留，softAPIP() 判不了成败
  // v0.9.8：关掉 modem sleep。AP 模式下开着省电会让信标间歇停发、TX 排队阻塞，
  // 现象就是"扫描时有时无""握手到 authenticating 就断"以及主循环被 endPacket 卡住数秒。
  // 等价 esp_wifi_set_ps(WIFI_PS_NONE)，对应 ESP-FAQ「disconnections → disable Modem-sleep」。
  WiFi.setSleep(false);
  applyWifiProtocol();  // v0.9.24：WIFI_LEGACY_ONLY 时只留 11b/11g（M14 对照）
  udp.begin(UDP_PORT);
#if !ONENET_ENABLE
  apOtaBegin();   // v0.9.50：纯 AP 本地 HTTP OTA（手机 App 上传 bin）
#endif

  // 本地显示：OLED 找不到不会中止启动，只是把显示功能降级掉
#if OLED_ENABLE
  oledBegin();
#endif
#if VIBE_ENABLE
  // 体感通道：必须在 oledBegin() 之后（共用 I2C），但 OLED 不存在也要试 —— 里面有 Wire.begin
  vibeBegin();
#endif
  ledUpdate();
  g_lastActivityMs = millis();  // 上电开始计无操作时间（任务书 1(6)）

  pkt.magic = PACKET_MAGIC;
  pkt.id = DEVICE_ID;

  // v0.9.13：横幅再带回 idle=，待机总开关是开着还是关着一眼可见
  // （1 = 30 s 进待机、15 min 深度休眠；串口 s 可切）。
  // v0.9.49：滤波口径 = 3 点滑动平均 + 一阶低通；Gd 打组合总群延迟，GdE 为其中 EMA 分量。
  float gd_ema = js_group_delay_ms(g_alpha, (float)SAMPLE_HZ);
  float gd_tot = gd_ema + js_ma_group_delay_ms((float)SAMPLE_HZ);
  // v0.9.56（P1-7）：MA 窗口在 joystick_core.c 里固定 3 点（因果均值），横幅直接打 3，不再引假宏 FILTER_MA_WIN
  Serial.printf("# DWGC joystick %s | S3 | Fs=%d Hz Fp=%d Hz | alpha=%.3f tau=%.1f ms MA=3 Gd=%.1f ms GdE=%.2f | tinv=%d axinv=0x%02X | idle=%d | az=%d tdead=%.0f dz=%.0f\r\n",
                FW_VERSION, SAMPLE_HZ, TELEMETRY_HZ, g_alpha, FILTER_TAU_MS, gd_tot, gd_ema,
                g_cfg.trig_invert, g_cfg.axis_inv, g_idleEn, g_autoZeroEn,
                g_cfg.trig_dead_mv, g_cfg.joy_deadzone_mv);
  // v0.9.4：AP 真假判定行。softap=1 且 ch 合理才是真的起来了；
  // softap=0 说明射频没起（供电跌落/驱动初始化失败），此时 WiFi 列表里必然搜不到。
  Serial.printf("# ap: softap=%d ch=%d mode=%d txp=%d ps=%d\r\n",
                apOk ? 1 : 0, WiFi.channel(), (int)WiFi.getMode(), (int)WiFi.getTxPower(),
                (int)WiFi.getSleep());
  Serial.printf("# center L=%.0f/%.0f R=%.0f/%.0f T=%.0f mV | sample_cost=%lu us | AP=%s IP=%s\r\n",
                g_cal.off_x, g_cal.off_y, g_cal.off_x2, g_cal.off_y2,
                g_cal.trig_center_mv, (unsigned long)cost,
                WIFI_SSID, WiFi.softAPIP().toString().c_str());
  #if ONENET_ENABLE
  onenetBegin();   // v0.9.28：M33 档案云端托管。必须在 softAP 起来之后调（APSTA）
#endif
  Serial.println("# t_us,x,y,x2,y2,trig,btn,vbat,seq");
  tLastStat = millis();
}

// ---------------- 主循环：只负责上报、HID、统计、指令 ----------------
void loop() {
  uint32_t now = (uint32_t)micros();

  // v0.9.8：发送周期按"有没有客户端"自适应。
  //   有人听（station 在线，或刚掉线 1.5 s 内）→ 100 Hz，指标口径不变；
  //   没人听 → 10 Hz 保活，避免对着空口 100 Hz 灌包把 TX 队列堵死、把主循环钉住。
  uint8_t staNum = WiFi.softAPgetStationNum();
  uint32_t mnow = millis();
#if !ONENET_ENABLE
  apOtaLoop();    // v0.9.50：处理手机端 HTTP OTA 上传/状态查询
#endif
#if VIBE_ENABLE
  // 体感通道自己按 100 Hz 节流；MPU 不在线时立即返回，成本是一次 bool 判断
  vibeUpdate(mnow);
#endif
  #if ONENET_ENABLE
  // v0.9.28：MQTT 每 200 ms 只跑一次，且只做非阻塞的 loop()/重连，别钉住 5 ms 采样节拍
  static uint32_t s_mqttPollMs = 0;
  if (mnow - s_mqttPollMs >= ONENET_POLL_MS) { s_mqttPollMs = mnow; onenetLoop(mnow); }
  #endif
  if (staNum > 0) g_lastClientMs = mnow;
  bool clientAlive = (staNum > 0) || (mnow - g_lastClientMs < CLIENT_GRACE_MS);
  uint32_t sendPeriod = clientAlive ? SEND_PERIOD_US : SEND_PERIOD_IDLE_US;

  // —— v0.9.30：M8 阶跃自测吐数 ——
  // 必须放在发送判据外面：采样 200 Hz、发送只有 100 Hz，若跟着发送节拍吐，
  // 每轮多积 1 条，512 深的环 5 s 就爆。这里每轮主循环吐 1 条，正好 200 Hz 对齐采样。
  if (g_stepMode) {
    if ((uint16_t)(g_stepWr - g_stepRd) > 0 && Serial.availableForWrite() >= 40) {
      uint16_t r = g_stepRd;
      StepRec *rec = &g_stepLog[r % STEP_LOG_CAP];
      Serial.printf("STEP,%lu,%d,%d\r\n", (unsigned long)rec->el_us, (int)rec->raw, (int)rec->filt);
      g_stepRd = r + 1;   // 只有真吐出去才推进读指针，吐不动就让它积着
    }
    if ((uint32_t)(now - g_stepT0Us) >= (uint32_t)STEP_TOTAL_MS * 1000UL) {
      g_stepMode = 0;
      // v0.9.31（D9）：按进自测前的状态恢复，不再无条件打开 —— 12-15 实测先 q 关掉、
      // 跑完 x 又被打开，串口接着刷屏。上一次 12-13 的教训（忘恢复导致抓包空白）仍成立，
      // 只是把"恢复"改成"还原"。
      csvOn = g_csvBeforeStep;
      Serial.printf("# step test end (drop=%lu, csv=%s)\r\n",
                    (unsigned long)g_stepDrop, csvOn ? "on" : "off");
    }
  }

  if (now - tLastSend >= sendPeriod) {
    uint32_t wr = g_wr, rd = g_rd;

    if (wr != rd) {
      SampleRec s = g_ring[(wr - 1) & (RING_CAP - 1)];  // 取最新一帧，保证延迟最低
      g_rd = wr;

      // v0.9.17：发送相位改成"累加"，不再重置到当前时刻。
      //   原来 tLastSend = now 会把主循环每轮的固定迟到（OLED 刷新 + 统计 + Wi-Fi 轮询，
      //   0.5—1 ms）全额累加进每一个发送周期，永远不会被补回来：
      //   10000/(10000+~500) ≈ 95 Hz —— 正是 M2 实测 95 fps 的来源，空口与采样都没问题
      //   （同期 dt_us avg=5000、drop=0 一直干净）。
      //   累加后迟到会在下一周期被吃掉，平均正好 100 Hz；落后超过 4 个周期（待机恢复、
      //   断链重连后的连发风险）就重锚，避免一次性补发一串。
      tLastSend += sendPeriod;
      if (now - tLastSend > sendPeriod * 4) tLastSend = now;

      // 断线回中（任务书 1(4)）：AP 下一个客户端都没有时，轴值强制归零。
      // 否则上位机重连后会先看到"卡在最后位置"的假输入 —— 手已经松开了，
      // 角色却还在往一个方向走，这是无线手柄最典型的投诉。
      int16_t rx = g_linkLost ? 0 : s.x;
      int16_t ry = g_linkLost ? 0 : s.y;
      int16_t rx2 = g_linkLost ? 0 : s.x2;
      int16_t ry2 = g_linkLost ? 0 : s.y2;
      int16_t rt = g_linkLost ? 0 : s.trig;

      // —— 调试数据流（任务书 1(3) 的两条输出之一）——
      // 待机（任务书 1(6) 无操作休眠）期间整车停发，省电也省 Wi-Fi 空口占用。
      if (!g_standby && g_outMode != OUT_HID) {
        pkt.seq = seq++;
        pkt.x = rx;
        pkt.y = ry;
        pkt.x2 = rx2;
        pkt.y2 = ry2;
        pkt.trig = rt;
        pkt.buttons = s.buttons;
        pkt.vbat = s.vbat;

        // UDP 上报（16 B，100 帧/s = 1.6 kB/s）
        // v0.9.8：夹一次计时。断链时空口没人确认，endPacket() 可能阻塞几百 ms 到数秒；
        // 阻塞本身取消不掉，但至少要能被统计出来（串口 hz 行的 stall / stallmax），
        // 而不是像 v0.9.6 那样只表现为 seq 停滞、被上位机误记成丢包。
        uint32_t tTx = micros();
        udpSendTelemetry(&pkt, PACKET_SIZE);
        g_txCnt++;  // 只统计真的发出去了的帧，M2 由此可自证

        // v0.9.18：这一帧把按键新状态带出去了，结算 M11 时延
        if (g_keyPend) {
          uint32_t d = (uint32_t)micros() - g_keyEdgeUs;
          g_keyN++;
          g_keySumUs += d;
          if (d > g_keyMaxUs) g_keyMaxUs = d;
          g_keyLastUs = d;
          g_keyPend = 0;
          // v0.9.19：逐次明细，按 k 打开。按键是离散事件，实际使用中一秒能按好几次，
          // 所以不能默认常开，否则会灌满 CDC 缓冲、反过来拖慢主循环。
          if (g_keyLog) {
            Serial.printf("# key=%.2f ms btn=%u seq=%u\r\n",
                          d / 1000.0f, (unsigned)s.buttons, (unsigned)pkt.seq);
          }
        }
        uint32_t txUs = micros() - tTx;
        if (txUs > TX_STALL_LOG_US) {
          g_txStall++;
          if (txUs > g_txStallMaxUs) g_txStallMaxUs = txUs;
        }
      }

      // —— 游戏控制器输出（任务书 1(3) 的另一条）——
      // v0.9.57：HID 发送已移出本发送判据，改由下方独立的 HID_PERIOD_US（5 ms）节拍驱动。
      //   改前 HID 块写在这里面：有客户端上限 100 Hz、无客户端被 10 Hz 保活拖到最长 100 ms。
      //   16 B 报文 / CSV 半速打印仍按本门控（UDP 节拍）走，未变。

      // CSV 半速打印（50 Hz）；缓冲区不足时跳过该行，避免阻塞主循环连带拖慢采样
      // 注意：USB CDC 的发送缓冲只有 64 B，判据不能写 >80，否则永远进不去
      // 2026-12-08：CSV 改打原始轴值 s.x 而不是 rx。
      //   原来打 rx 会继承"断线回中"——没有客户端连 AP 时 g_linkLost=1，rx..rt 全被置 0，
      //   串口调试看到的永远是 0，无法测满量程。断线回中只该作用于 UDP/HID 这两条对外输出，
      //   调试口必须能看到真实值，否则每次量程都要先把电脑连上 AP（会断外网）。
      if (csvOn && !g_standby && g_outMode != OUT_HID && (seq & 1) && Serial.availableForWrite() >= 48) {
        Serial.printf("%lu,%d,%d,%d,%d,%d,%u,%u,%u\r\n",
                      (unsigned long)s.t_us, s.x, s.y, s.x2, s.y2, s.trig,
                      s.buttons, s.vbat, pkt.seq);
      }
    } else if (now - tLastSend > SEND_PERIOD_US * 4) {
      tLastSend = now;  // 无新样本时防止时间戳停滞导致突然连发
    }
  }

  // —— v0.9.58：原 v0.9.57 写在 loop() 里的 5 ms HID 发送块已移到 hidTask（见 setup 之前）——
  //   报文/判据/心跳/埋点保持不变，只换执行上下文与非阻塞发送接口，避免 loop 卡顿与
  //   SendReport 同步等待主机完成回调把 200 Hz 节拍拖成约 90—110 条/s。

  // —— 心跳帧：固定 100 ms 一发，与数据帧独立计频 ——
  // 数据帧停发（无新样本 / 断线回中）时，心跳仍能让上位机判"设备在线"。
  static uint32_t tLastHb = 0;
  if (millis() - tLastHb >= HB_PERIOD_MS) {
    tLastHb = millis();
    hb.magic = HB_MAGIC;
    hb.id = DEVICE_ID;
    hb.seq = hbSeq++;
    hb.uptime_ms = millis();
    hb.rail_mv = (uint16_t)(g_railMv < 0.0f ? 0.0f : (g_railMv > 65535.0f ? 65535.0f : g_railMv));
    hb.bat_low = g_batLow;
    hb.mode = g_outMode;
    hb.clients = (uint8_t)WiFi.softAPgetStationNum();
    hb.drift = g_driftAlarm;
    hb.flags = 0;
    hb.rsv = 0;
    if (!g_standby && g_outMode != OUT_HID) {
      udpSendTelemetry(&hb, HB_SIZE);
      // v0.9.16：记下"这一帧真的发出去了"的时刻，ack 回来时算往返。
      // 放在 endPacket 之后而不是之前：endPacket 本身可能阻塞（stall 统计就是抓它），
      // 记在之前会把阻塞时间算进 RTT，虚高且不稳定。
      g_hbSentUs = micros();
      g_hbPending = 1;
    }
  }

  // —— 收上位机 ack（magic 0xA7，协议见 README 报文表）——
  // 上位机每收到一个心跳就回 2 字节 {0xA7, 0x01}。心跳 100 ms 一发，所以正常链路下
  // 这里 100 ms 就有一个包；连续 3 个收不到即 300 ms，对应方案书 M15 的判定窗。
  // 用 while 把缓冲抽干：一次 parsePacket 可能同时躺着数据帧回环和多个 ack。
  while (udp.parsePacket() > 0) {
    uint8_t rxbuf[128];   // v0.9.50：0xAB 整包写槽 = 5 B 头 + 92 B ParamBlob，原 8 B 缓冲会截断
    int rn = udp.read(rxbuf, sizeof(rxbuf));

    // v0.9.38：任何来自客户端的包都刷新"手机/上位机地址"。
    // 固件之后把 0xA5/0xA6 同时补发给它，手机端才能看到实时轴值与心跳。
    IPAddress rip = udp.remoteIP();
    uint16_t rport = udp.remotePort();
    if (rn > 0 && rip != IPAddress(0, 0, 0, 0)) {
      g_peerIp = rip;
      g_peerPort = rport;
      g_peerMs = millis();
    }

    if (rn >= 2 && rxbuf[0] == ACK_MAGIC) {
      g_lastAckMs = millis();
      g_ackSeen = 1;
      g_ackCnt++;
      // v0.9.16：这条 ack 对应最近一次心跳，算出往返时间。
      // 只算"有待确认心跳"的那些，避免把上位机连发/重复的 ack 当样本（会拉低均值、骗出好看的数）。
      if (g_hbPending) {
        uint32_t rtt = micros() - g_hbSentUs;
        g_hbPending = 0;
        g_rttLastUs = rtt;
        g_rttSumUs += rtt;
        g_rttN++;
        if (rtt < g_rttMinUs) g_rttMinUs = rtt;
        if (rtt > g_rttMaxUs) g_rttMaxUs = rtt;
        if (g_rttLog) {
          Serial.printf("# rtt=%lu.%03lu ms\r\n",
                        (unsigned long)(rtt / 1000UL), (unsigned long)(rtt % 1000UL));
        }
      }
    } else if (rn >= 6 && rxbuf[0] == PARAM_REQ_MAGIC) {
      // 手机端的读/写参数请求；应答直接回给请求方地址
      handleParamReq(rxbuf, rn, rip, rport);
    } else if (rn >= 5 && rxbuf[0] == CFG_XFER_REQ_MAGIC) {
      // v0.9.50：手机端整包读取/恢复四套档案
      handleCfgXfer(rxbuf, rn, rip, rport);
    } else if (rn >= 3 && rxbuf[0] == KEYMAP_REQ_MAGIC) {
      // v0.9.54：上位机下发/读回按键映射与宏（任务书 2(2)，终端 HID 生效）
      handleKeyMap(rxbuf, rn, rip, rport);
    }
  }

  // —— 链路状态：100 ms 判一次（任务书 1(4) 断线判定）——
  // 两条判据，固件自动选，见 config.h 的注释：
  //   ① 收到过 ack → 以 ack 为准：300 ms（连续丢 3 个 100 ms 心跳）没收到就判为断线。
  //      这是方案书 M15「≤300 ms」唯一能达标的做法 —— 靠 AP station 表判不出来，
  //      射频断开后 station 表要等 inactivity 超时才更新（默认可达数分钟）。
  //   ② 从未收到过 ack（老上位机 / 只跑 tools/udp_recv.py）→ 退回「无客户端 + 3 s」，
  //      否则不发 ack 的上位机会被误判为断线、轴值全被压成 0。
  // AP 模式下"自动重连"由客户端发起，固件侧只做两件事：判到断线就把轴值回中（见上面的
  // rx/ry/rx2/ry2/rt），客户端一回来立刻恢复上报、不做任何重连冷却。
  static uint8_t lastMode = 0xFF;
  if ((uint8_t)g_outMode != lastMode) {
    lastMode = (uint8_t)g_outMode;
    g_ackSeen = 0;  // 切模式后重新学习上位机能力，避免 HID-only 模式下沿用旧 ack 判据
  }
  static uint32_t tLinkChk = 0;
  if (millis() - tLinkChk >= LINK_CHK_MS) {
    tLinkChk = millis();
    uint32_t mnow = millis();
    int n = WiFi.softAPgetStationNum();
    if (n > 0) g_lastLinkMs = mnow;  // station 表能说明"链接着"，只是慢，留着做②的输入

    bool lost;
    if (g_ackSeen) {
      lost = (mnow - g_lastAckMs) > ACK_TIMEOUT_MS;
    } else {
      lost = (n == 0) && (mnow - g_lastLinkMs > LINK_LOST_MS);
    }

    if (lost && !g_linkLost) {
      g_linkLost = 1;
      Serial.printf("# link: lost (%s), axes centered\r\n", g_ackSeen ? "ack timeout" : "no client");
    } else if (!lost && g_linkLost) {
      g_linkLost = 0;
      Serial.printf("# link: back (%s), resumed\r\n", g_ackSeen ? "ack" : "station");
    }
    // 注意：这里**不**用"链路在"去刷新无操作计时。
    // 早先那样写是为了"避免正在调参时被休眠"，但副作用是只要上位机连着，M28 的
    // 「无操作 30 s 进入休眠」就永远测不出来 —— 指标等于废掉。改为只认摇杆/按键动作，
    // 调参场景用串口 s 键临时关掉待机逻辑。
  }

  // —— 无操作待机 / 自动关机（任务书 1(6)，阈值见 config.h 的 IDLE_* ）——
  // 两段：先待机（关屏、停上报，动一下摇杆立刻恢复），再关机（深度休眠，约 10 µA）。
  // g_idleEn=0 时整段跳过 —— 串口 s 键可切，装机和长时跑数据时用，避免"演示到一半睡着了"。
  static uint32_t tIdleChk = 0;
  if (g_idleEn && millis() - tIdleChk >= 250) {  // 250 ms：退出待机要快，1 s 会让"推了没反应"被当成卡死
    tIdleChk = millis();
    uint32_t idle = millis() - g_lastActivityMs;

    if (!g_standby && idle >= IDLE_SLEEP_MS) {
      g_standby = 1;
      Serial.println("# idle: standby (display off, telemetry paused)");
#if OLED_ENABLE
      g_oledOn = false;
      if (g_oledOk) {
        g_oled.clearDisplay();
        g_oled.display();
      }
#endif
      ledUpdate();
    } else if (g_standby && idle < IDLE_SLEEP_MS) {
      g_standby = 0;
      // v0.9.22：把触发唤醒的轴值一起打出来，下一次被打断能直接定位是哪一路
      Serial.printf("# idle: resumed (x=%d y=%d trig=%d btn=%u)\r\n",
                    (int)g_actX, (int)g_actY, (int)g_actTrig, (unsigned)g_actBtn);
#if OLED_ENABLE
      g_oledOn = true;
#endif
      ledUpdate();
    }

#if POWEROFF_ENABLE
    // "自动关机"在无硬件电源开关的板子上只能等价为深度休眠：
    // 主控与 Wi-Fi 全部断电域关掉，功耗从约 100 mA 掉到约 10 µA。
    if (idle >= IDLE_POWEROFF_MS) {
      Serial.println("# idle: auto power off (deep sleep)");
      Serial.flush();
      doDeepSleep();
    }
#endif
  }

  // —— 本地显示与指示灯：1 Hz 灯、500 ms 屏（任务书 1(6)）——
  static uint32_t tLed = 0;
  if (millis() - tLed >= 1000) {
    tLed = millis();
    ledUpdate();
  }
#if OLED_ENABLE
  // v0.9.19：屏幕刷新已搬到 oledTask（core 0），主循环里不再调用 oledDraw()
#endif

  // —— 漂移检测（任务书 1(5) 的延伸，方案书 M24）——
  // 电位器的中位会随温度、机械松动、碳膜磨损缓慢漂移。已经标定过的中点若在
  // 静止状态下持续偏出 DRIFT_THRESH_MV，说明"松手"已经不等于"回中"，
  // 表现为角色自己缓慢移动 —— 这类问题靠玩的时候感知不到，必须固件主动报。
  // 判据分两层：①只统计静止样本（瞬时值在 2 倍死区内），手在推的时候不算；
  //            ②偏移必须持续 DRIFT_WIN_MS（60 s），过滤掉偶发热漂。
  static uint32_t tDriftChk = 0;
  static float stillAvg[4] = { 0, 0, 0, 0 };
  static bool overStart[4] = { false, false, false, false };
  static uint32_t overMs[4] = { 0, 0, 0, 0 };
  if (millis() - tDriftChk >= 100) {
    tDriftChk = millis();
    const float cur[4] = { g_filt.x, g_filt.y, g_filt.x2, g_filt.y2 };
    // 漂移基准必须是"标定零点"g_zeroBase，不是被跟踪量挪动过的 g_cal 中位。
    // 否则自动零点跟踪会把漂移告警一起抹掉，M24 变成永远不报警的假达标。
    const float ctr[4] = { g_zeroBase[0], g_zeroBase[1], g_zeroBase[2], g_zeroBase[3] };
    const float moveGate = g_cfg.joy_deadzone_mv * 2.0f;

    // —— v0.9.26 静置自动零点跟踪 ——
    // 只在"四轴全部落在死区内"时才开始计时：此时输出必然为 0，挪中位不会
    // 在游戏里产生可见跳变。任何一轴超出 moveGate 就视为有人在推，计时清零。
    static uint32_t quietMs = 0;
    static uint32_t tQuietChk = 0;
    static bool quietInit = false;
    if (!quietInit) { quietInit = true; tQuietChk = millis(); }   // 首次进入别把开机时间算成"静置"
    if (g_autoZeroEn && !g_stepMode) {   // v0.9.30：自测注入期间不许挪中位，否则等于在测一条被补偿过的曲线
      bool quiet = true;
      for (int i = 0; i < 4; i++) {
        if (fabsf(cur[i] - (g_zeroBase[i] + g_zeroAdjust[i])) > g_cfg.joy_deadzone_mv * 0.9f) {
          quiet = false;
          break;
        }
      }
      if (!quiet) {
        quietMs = 0;
      } else {
        uint32_t d = millis() - tQuietChk;
        tQuietChk = millis();
        quietMs += d;
      }
      if (quiet && quietMs >= AUTOZERO_QUIET_MS) {
        for (int i = 0; i < 4; i++) {
          float eff = g_zeroBase[i] + g_zeroAdjust[i];
          float res = cur[i] - eff;              // 正 = 实测偏大，需要把中位往上挪
          if (fabsf(res) < AUTOZERO_STEP_MV) continue;   // 已经够准，不再动
          float step = (res > 0.0f) ? AUTOZERO_STEP_MV : -AUTOZERO_STEP_MV;
          float adj = g_zeroAdjust[i] + step;
          if (adj >  AUTOZERO_MAX_MV) adj =  AUTOZERO_MAX_MV;
          if (adj < -AUTOZERO_MAX_MV) adj = -AUTOZERO_MAX_MV;
          g_zeroAdjust[i] = adj;
          /* 中位取"基准 + 跟踪量"，写回转成实际生效值供 js_map 使用。
           * 不调 saveParams()：跟踪量每次上电重新收敛，避免 100 ms 一次的 flash 擦写。 */
          switch (i) {
            case 0: g_cal.off_x  = g_zeroBase[0] + adj; break;
            case 1: g_cal.off_y  = g_zeroBase[1] + adj; break;
            case 2: g_cal.off_x2 = g_zeroBase[2] + adj; break;
            default: g_cal.off_y2 = g_zeroBase[3] + adj; break;
          }
        }
      }
    } else {
      quietMs = 0;
      tQuietChk = millis();
    }

    bool any = false;
    for (int i = 0; i < 4; i++) {
      if (fabsf(cur[i] - ctr[i]) > moveGate) {
        // 手在推：不计入漂移，同时把慢平滑拉回真实位置，避免下次判静止时读到旧值
        stillAvg[i] = cur[i];
        overStart[i] = false;
        continue;
      }
      stillAvg[i] = stillAvg[i] * 0.98f + cur[i] * 0.02f;  // 约 5 s 时间常数
      if (fabsf(stillAvg[i] - ctr[i]) > DRIFT_THRESH_MV) {
        if (!overStart[i]) {
          overStart[i] = true;
          overMs[i] = millis();
        }
        if (millis() - overMs[i] >= DRIFT_WIN_MS) any = true;
      } else {
        overStart[i] = false;
      }
    }
    if ((uint8_t)any != g_driftAlarm) {
      g_driftAlarm = any ? 1u : 0u;
      Serial.printf("# drift: %s\r\n",
                    any ? "ALARM - still point moved, press c to recalibrate"
                        : "cleared");
      // 12-12：漂移不止是"角色自己走"，它还会抬高空载轴值，让待机与自动关机失效
      // （ACTIVITY_MIN 已提到 60 兜住小漂移，但漂到 3% 以上仍会打死待机）。
      if (any) {
        Serial.println("# hint: 零点已偏出 ACTIVITY_MIN 的余量，待机/自动关机可能不再触发，按 z 重取中位");
      }
    }
  }

  // 每秒打印一次采样质量：实际频率、抖动、丢样数、链路判据与 ack 数
  if (millis() - tLastStat >= 1000) {
    tLastStat = millis();
    uint32_t n = g_dt_n;
    uint32_t avg = n ? (g_dt_sum / n) : 0;
    uint32_t rttN = g_rttN;
    uint32_t rttAvg = rttN ? (uint32_t)(g_rttSumUs / rttN) : 0;
    uint32_t keyN = g_keyN;
    uint32_t keyAvg = keyN ? (uint32_t)(g_keySumUs / keyN) : 0;
    Serial.printf("# hz=%lu dt_us min=%lu avg=%lu max=%lu cost=%lu drop=%lu tx=%lu key_n=%lu key_avg_us=%lu key_max_us=%lu key_last_us=%lu bat=%.2fV low=%u drift=%u link=%u ack=%lu rtt_us min=%lu avg=%lu max=%lu n=%lu stall=%lu stallmax_ms=%lu\r\n",
                  (unsigned long)g_hz_count,
                  (unsigned long)(g_dt_min == 0xFFFFFFFF ? 0 : g_dt_min),
                  (unsigned long)avg, (unsigned long)g_dt_max,
                  (unsigned long)g_sampleCost,
                  (unsigned long)g_drop,
                  (unsigned long)g_txCnt,
                  (unsigned long)keyN, (unsigned long)keyAvg,
                  (unsigned long)g_keyMaxUs, (unsigned long)g_keyLastUs,
                  (double)(g_railMv / 1000.0f),
                  (unsigned)g_batLow, (unsigned)g_driftAlarm,
                  (unsigned)g_linkLost, (unsigned long)g_ackCnt,
                  (unsigned long)(g_rttMinUs == 0xFFFFFFFFUL ? 0 : g_rttMinUs),
                  (unsigned long)rttAvg, (unsigned long)g_rttMaxUs, (unsigned long)rttN,
                  (unsigned long)g_txStall, (unsigned long)(g_txStallMaxUs / 1000UL));
    g_hz_count = 0;
    g_txCnt = 0;  // 每秒窗口清零，hz 行的 tx= 就是这一秒实发帧数
    g_keyN = 0;
    g_keySumUs = 0;
    g_keyMaxUs = 0;  // 按键时延同样按秒开窗，key_last_us 保留
    g_dt_n = 0;
    g_dt_sum = 0;
    g_dt_min = 0xFFFFFFFF;
    g_dt_max = 0;
    // RTT 统计窗同步清零：每秒一段，导出后按窗算 P50/P95 或直接看 min/avg/max
    g_rttMinUs = 0xFFFFFFFFUL;
    g_rttMaxUs = 0;
    g_rttSumUs = 0;
    g_rttN = 0;
  }

  // 串口指令：c=一键校准(quick cal)，r=清极值，m=切输出模式，q=开关 CSV，i=网络信息，
  //           w=重开热点，p=Wi-Fi NVS 急救（v0.9.6），s=开关无操作待机/自动关机，
  //           +=死区增，-=死区减，t=扳机方向取反（v0.9.11，不落盘），z=只重取中位（v0.9.14），v=原始 mV 回读（v0.9.15）
  while (Serial.available()) {
    char c = Serial.read();
    if (c == 'c') {
      // v0.9.50：与 App field 10 val=2 共用 runCalibFromLatest()；按下时摇杆、扳机须在中位。
      runCalibFromLatest(true);  // 任务书 1(5)：零点 + 极值 → 完整校准曲线，并落盘
    } else if (c == 'z') {
      // v0.9.14：只重取中位，不动实测量程。
      // c 会把极值一起写，而极值只认"本次上电后真正推到的端点"——
      // 上电后没把每根轴推到底就按 c，会把 54..3135 这类实测端点退回标称 0..3100，
      // 等于把标定做坏一次。中位漂移（松手还有几到几十 mV 输出、待机进不去）时用 z。
      runCalibFromLatest(false); // v0.9.50：与 App field 10 val=3 共用
    } else if (c == 'r') {
      // 极值重新学习：换了电位器、或发现曲线被一次误操作带偏时用
      clearExtremes();
      Serial.println("# ext: reset. push every axis to its limits, then press c");
    } else if (c == 'm') {
      // 任务书 1(3)：双模输出可切换。三档循环 BOTH→HID→UDP。
      // 用串口一键切，同时落盘，下次上电沿用上次模式。
      g_outMode = (g_outMode == OUT_BOTH)  ? OUT_HID
                  : (g_outMode == OUT_HID) ? OUT_UDP
                                           : OUT_BOTH;
      const char *nm = (g_outMode == OUT_HID)   ? "HID only (game controller)"
                       : (g_outMode == OUT_UDP) ? "UDP+CSV only (debug stream)"
                                                : "BOTH (HID + UDP)";
      Serial.printf("# output mode = %u : %s\r\n", (unsigned)g_outMode, nm);
      saveParams();
    } else if (c == 'q') {
      csvOn = !csvOn;
      Serial.printf("# csv=%s\r\n", csvOn ? "on" : "off");
    } else if (c == 'i') {
      // v0.9.35：原来只打 softAPIP（恒 192.168.4.1），看不出 STA 到底连没连上热点，
      // 12-15 就因此误判过"没联网"。现在把 STA 的 IP 与 MQTT 状态一起打。
      char sta[20] = "-";
      int st = WiFi.status();
      if (st == WL_CONNECTED) snprintf(sta, sizeof(sta), "%s", WiFi.localIP().toString().c_str());
      int mq = 0;
      #if ONENET_ENABLE
      mq = g_mqttUp;
      #endif
      Serial.printf("# IP=%s clients=%d heap=%lu | sta=%s(%d) mqtt=%d\r\n",
                    WiFi.softAPIP().toString().c_str(),
                    WiFi.softAPgetStationNum(),
                    (unsigned long)ESP.getFreeHeap(),
                    sta, st, mq);
    } else if (c == 'w') {
      // v0.9.4：AP 重试 + 状态回读。若启动时 softap=0（射频没起），
      // 敲一次 w 当场重试，不必拔电重启；重试成功即刻开始发信标。
      WiFi.mode(WIFI_AP);
      // v0.9.52：不设 setTxPower，保持默认满功率（txp 回读应为 80 ≈ 20 dBm）
      bool ok = WiFi.softAP(WIFI_SSID, WIFI_PASS, WIFI_CHANNEL, 0, WIFI_MAX_CONN);
      WiFi.setSleep(false);  // v0.9.8：重开热点也把 modem sleep 关掉
      applyWifiProtocol();   // v0.9.24：重开热点会重置协议，仅 11b/g 时要再设一次
      Serial.printf("# ap: softap=%d ch=%d mode=%d txp=%d ps=%d clients=%d ip=%s\r\n",
                    ok ? 1 : 0, WiFi.channel(), (int)WiFi.getMode(),
                    (int)WiFi.getTxPower(), (int)WiFi.getSleep(), WiFi.softAPgetStationNum(),
                    WiFi.softAPIP().toString().c_str());
    } else if (c == 'p') {
      // v0.9.6：Wi-Fi NVS 急救。清 nvs.net80211 与 phy 两个命名空间后重启，
      // 让 esp_wifi_init 读到空配置并重新跑 PHY 校准。摇杆标定（"dwgc"）不受影响。
      Serial.println("# purge: wifi nvs reset requested");
      purgeWifiNvs();
      delay(1200);
      ESP.restart();
    } else if (c == 's') {
      // 无操作待机/自动关机的总开关。默认开（任务书 1(6) 要求休眠与自动关机）。
      // 装机调试、要连续长跑采数据时按一下关掉，免得 30 s 后自己睡过去。
      // 不落盘：重启后回到默认开 —— 安全性优先，谁都能忘，但"忘了开"会让指标不成立。
      g_idleEn = !g_idleEn;
      if (!g_idleEn && g_standby) {  // 关掉时若正处于待机，立刻恢复
        g_standby = 0;
#if OLED_ENABLE
        g_oledOn = true;
#endif
        ledUpdate();
      }
      g_lastActivityMs = millis();
      Serial.printf("# idle: %s (sleep %lu s / poweroff %lu s)\r\n",
                    g_idleEn ? "on" : "off",
                    (unsigned long)(IDLE_SLEEP_MS / 1000UL),
                    (unsigned long)(IDLE_POWEROFF_MS / 1000UL));
    } else if (c == 't') {
      // v0.9.11：扳机方向运行时切换。方向这种东西只能上手试，试错一次重编烧录要两分钟，
      // 现场按一个字符就翻，比改 TRIGGER_INVERT 重烧划算。
      // 不落盘：重启回到 config.h 的 TRIGGER_INVERT，避免"手滑按一下"被永久记住。
      g_cfg.trig_invert = !g_cfg.trig_invert;
      Serial.printf("# trig: invert=%d (push down -> %s)\r\n",
                    g_cfg.trig_invert, g_cfg.trig_invert ? "+1000" : "-1000");
    } else if (c == 'v') {
      // v0.9.15：原始 mV 回读。判断"接线脱开/ADC 悬空"最直接的手段：
      // 五路同时接近 3135 mV 就是悬空（输入被拉到 3V3），不是杆子推到边了。
      // v0.9.51：同 copyLatestSample 口径，避免 wr == g_rd 时串口 v 也不打印 raw
      SampleRec s;
      if (copyLatestSample(&s)) {
        Serial.printf("# raw mV: LX=%.0f LY=%.0f RX=%.0f RY=%.0f T=%.0f VBAT=%.1f\r\n",
                      s.raw[0], s.raw[1], s.raw[2], s.raw[3], s.raw[4], s.raw[5]);
        Serial.printf("# zero mV: LX=%.0f LY=%.0f RX=%.0f RY=%.0f T=%.0f\r\n",
                      g_cal.off_x, g_cal.off_y, g_cal.off_x2, g_cal.off_y2,
                      g_cal.trig_center_mv);
        // v0.9.40：把扳机标定打出来 —— 「轻推就 ±1000」先看 span 是不是被学小了
        Serial.printf("# trig cal: center=%.0f mV span-=%.0f span+=%.0f dead=%.0f invert=%d (nominal %.0f/%.0f)\r\n",
                      g_cal.trig_center_mv, g_cal.trig_span_neg_mv, g_cal.trig_span_pos_mv,
                      g_cfg.trig_dead_mv, g_cfg.trig_invert,
                      (double)TRIGGER_SPAN_NEG_MV, (double)TRIGGER_SPAN_MV);
        // v0.9.26：把"标定基准"与"跟踪补偿"分开打，才能判断残差是漂移还是没跟到
        Serial.printf("# base mV: LX=%.0f LY=%.0f RX=%.0f RY=%.0f  adj L=%.0f/%.0f R=%.0f/%.0f autozero=%d\r\n",
                      g_zeroBase[0], g_zeroBase[1], g_zeroBase[2], g_zeroBase[3],
                      g_zeroAdjust[0], g_zeroAdjust[1], g_zeroAdjust[2], g_zeroAdjust[3],
                      (int)g_autoZeroEn);
      }
    } else if (c == 'l') {
      // v0.9.16：RTT 明细开关。默认只进 hz 行（每秒一行，看得到趋势）；
      // 要算 P50/P95/σ 时打开，逐包打印 # rtt=，串口落盘后用 Python 统计。
      // 不落盘：重启回默认关，避免长期 10 行/s 的日志灌爆串口缓冲、反过来影响采样节拍。
      g_rttLog = !g_rttLog;
      Serial.printf("# rttlog=%s\r\n", g_rttLog ? "on (每个 ack 一行)" : "off (仅 hz 行汇总)");
    } else if (c == 'k') {
      // v0.9.19：逐次打印按键时延（M11）。hz 行只有每秒的 n/avg/max，
      // 要算 P50/P95 就必须有逐次明细；但按键在使用中很密，默认关。
      g_keyLog = !g_keyLog;
      Serial.printf("# keylog=%s\r\n", g_keyLog ? "on (每次按键一行)" : "off (仅 hz 行汇总)");
    } else if (c == 'o') {
      // v0.9.23：手动立刻进深睡。自动关机要等 15 min，现场验证唤醒源根本等不起；
      // 这条命令让"睡下去会不会秒醒 / 按 A 能不能醒"十秒内就能验完。
      // 不落盘，也不改任何状态：醒来即复位重启。
      Serial.println("# manual power off (deep sleep)");
      Serial.flush();
      doDeepSleep();
    } else if (c == '+' || c == '-') {
      // M6（任务书原文）：死区半径 2%—10% 可调、默认 5%。原来只能是编译期常量，改一次要重编烧写，
      // 现场根本没法调到合适的值。这里给运行时步进：每步 15 mV ≈ 1%，
      // 钳在 DEADZONE_MIN_MV—DEADZONE_MAX_MV（29—145 mV = 1450 mV 正向跨度的 2%—10%）。
      // v0.9.56（P0-4）：上下限改引 config.h 宏，与 UDP 0xA8 field=1 共用同一对值。
      const float ref = (float)(ADC_SAT_MV - JOY_CENTER_REF_MV);
      float dz = g_cfg.joy_deadzone_mv + (c == '+' ? 15.0f : -15.0f);
      if (dz < (float)DEADZONE_MIN_MV) dz = (float)DEADZONE_MIN_MV;
      if (dz > (float)DEADZONE_MAX_MV) dz = (float)DEADZONE_MAX_MV;
      g_cfg.joy_deadzone_mv = dz;
      Serial.printf("# deadzone=%.0f mV (%.1f%% of %.0f mV)  [%d-%d mV 即 2%%-10%% 可调, +/- 步进 15 mV]\r\n",
                    dz, dz / ref * 100.0f, ref, DEADZONE_MIN_MV, DEADZONE_MAX_MV);
      saveParams();
    } else if (c == 'g') {
      // v0.9.26：静置自动零点跟踪开关。验证 M24（漂移告警）时需要关掉，
      // 否则输出被补偿、告警也可能被误读成"没有漂移"。不落盘。
      g_autoZeroEn = g_autoZeroEn ? 0 : 1;
      Serial.printf("# autozero=%s (adj L=%.0f/%.0f R=%.0f/%.0f mV)\r\n",
                    g_autoZeroEn ? "on" : "off",
                    g_zeroAdjust[0], g_zeroAdjust[1], g_zeroAdjust[2], g_zeroAdjust[3]);
    #if ONENET_ENABLE
  } else if (c == 'E') {
    // v0.9.28：M33 导出。耗时口径 = export start → 平台 post/reply 回执，两个时间点都在本串口日志里
    // v0.9.29：E 是用户明确要求的导出，解除"空板自动标定不覆盖云端"的限制
    g_autoCalThisBoot = false;
    onenetPublishArchive();
  #endif
  #if ONENET_ENABLE
  } else if (c == 'F') {
    // v0.9.32：四套档案一起上云（cfg_p1..cfg_p4 + fw_ver）。大写 F，别和小写 f 混。
    onenetPublishProfiles();
  #endif
  } else if (c == 'R') {
    // v0.9.35：手动回退——把启动分区切到另一个 app 槽再重启。
    // 升级后跑不顺、或想退回上一版时用；两个槽都在 1.25 MB 内，新老固件各占一个。
    const esp_partition_t *cur = esp_ota_get_running_partition();
    const esp_partition_t *a0 = esp_partition_find_first(ESP_PARTITION_TYPE_APP, ESP_PARTITION_SUBTYPE_APP_OTA_0, NULL);
    const esp_partition_t *a1 = esp_partition_find_first(ESP_PARTITION_TYPE_APP, ESP_PARTITION_SUBTYPE_APP_OTA_1, NULL);
    const esp_partition_t *oth = (cur && a0 && cur->address == a0->address) ? a1 : a0;
    if (!cur || !oth) {
      Serial.println("# ota: 分区表里没有另一个 app 槽，无法回退");
    } else {
      uint8_t magic = 0;
      esp_partition_read(oth, 0, &magic, 1);
      if (magic != 0xE9) {
        Serial.printf("# ota: 另一个槽(%s)首字节 0x%02X 不是镜像，回退会变砖，已拒绝\n",
                      oth->label, magic);
      } else {
        esp_err_t e = esp_ota_set_boot_partition(oth);
        Serial.printf("# ota: boot -> %s (%s), restarting\n", oth->label, e == ESP_OK ? "ok" : "fail");
        if (e == ESP_OK) { delay(300); ESP.restart(); }
      }
    }
  } else if (c == 'x') {
      // v0.9.30：M8 阶跃自测。向 LX 注入 1650→2650 mV 理想阶跃，200 Hz 逐拍吐
      // "STEP,el_us,raw,filt"，10 s 自动结束。判的是**群延迟**，不是时间常数 τ。
      g_stepWr = 0;
      g_stepRd = 0;
      g_stepDrop = 0;
      g_csvBeforeStep = csvOn;    // v0.9.31（D9）：记住原状态，10 s 后按原值还原
      csvOn = false;              // 关掉 50 Hz CSV，免得两种行混在串口里
      g_stepT0Us = (uint32_t)micros();
      g_stepMode = 1;
      Serial.printf("# step test start: %d->%d mV, up@%d s down@%d s, total %d s, Fs=%d Hz\r\n",
                    (int)STEP_LO_MV, (int)STEP_HI_MV, STEP_UP_MS / 1000,
                    STEP_DOWN_MS / 1000, STEP_TOTAL_MS / 1000, SAMPLE_HZ);
      Serial.println("# STEP,el_us,raw_mv,filt_mv");
    } else if (c >= '1' && c <= '4') {
      // 四套参数档案：切到第 N 套。切完立刻把当前值写成 A/B，M33 的云端整包托管跟着换。
      profileLoad((uint8_t)(c - '0'));
    } else if (c == 'W') {
      // 大写 W：把当前参数存进"当前这一套"。小写 w 已被 AP 重开占用，别混。
      profileSave(g_profIdx);
    } else if (c == 'P') {
      profileList();
    } else if (c == 'C') {
      // v0.9.48：清空当前槽（先按 1..4 切到目标套，再按 C）；只删 NVS 的 pN，不动标定。
      profileClear(g_profIdx);
    } else if (c == 'S') {
      // v0.9.48：四套出厂预设恢复（先 1..4 选中目标套再切回立即生效）。
      profileReseedDefaults();
    } else if (c == 'y') {
      // 体感自检：不打数据流，只回一帧当前姿态，用来判断"模块到底通没通、角度对不对"
      #if VIBE_ENABLE
      vibePrint();
      #else
      Serial.println("# vibe: compiled out (VIBE_ENABLE=0)");
      #endif
    } else if (c == 'Y') {
      // v0.9.43：水平零位标定——模块平放时按大写 Y，把当前 pitch/roll 当 0°。
      #if VIBE_ENABLE
      vibeZeroLevel();
      #else
      Serial.println("# vibe: compiled out (VIBE_ENABLE=0)");
      #endif
    }
  }
}
