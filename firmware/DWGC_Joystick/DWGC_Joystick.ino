// ============================================================
// 无线体感游戏摇杆系统 —— 固件 v0.7
// 主控：ESP32-S3（N8R2），Arduino 框架，core esp32:esp32@3.3.10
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
// 串口指令：c = 以当前姿态重标四轴中位；q = 开/关 CSV 打印；i = 网络信息
// 报文：16 字节，见 config.h 注释，上位机与 Python 工具按同一布局解析
// ============================================================
#include <WiFi.h>
#include <WiFiUdp.h>
#include "USB.h"
#include "USBHIDGamepad.h"
#include "esp_timer.h"
#include "pins.h"
#include "config.h"
#include "joystick_core.h"

// ---------------- 报文结构（必须与上位机一致，按字节对齐） ----------------
struct __attribute__((packed)) Packet {
  uint8_t  magic;      // 0xA5
  uint8_t  id;         // 设备号
  uint16_t seq;        // 包序号，用于丢包统计
  int16_t  x;          // 左摇杆 X，已去中位，范围 ±2000
  int16_t  y;          // 左摇杆 Y
  int16_t  x2;         // 右摇杆 X
  int16_t  y2;         // 右摇杆 Y
  int16_t  trig;       // 扳机行程，中位 0，前推 +1000 / 回拉 −1000
  uint8_t  buttons;    // bit0=A bit1=B bit2=C
  uint8_t  vbat;       // 供电电压，单位 0.1 V（120 → 12.0V，表内分压后×2）
};

// ---------------- 全局对象 ----------------
USBHIDGamepad Gamepad;
WiFiUDP udp;
Packet pkt;
uint16_t seq = 0;

// 处理核心的状态（全部在采样回调里写，主循环只读环形缓冲）
static JsFilter  g_filt;
static JsCalib   g_cal;
static JsConfig  g_cfg;
static float     g_alpha = 1.0f;

// ---------------- 采样环形缓冲（单生产者 / 单消费者，无锁） ----------------
// 生产者 = esp_timer 回调，消费者 = loop()。容量取 2 的幂，索引用掩码。
#define RING_CAP 256
typedef struct {
  uint32_t t_us;                  // 采样时刻
  int16_t  x, y, x2, y2, trig;    // 已映射的轴值
  uint8_t  buttons, vbat;
  float    raw[6];                // 原始 mV，供 'c' 重标定使用
} SampleRec;

static SampleRec g_ring[RING_CAP];
static volatile uint32_t g_wr = 0, g_rd = 0, g_drop = 0;

// ---------------- 采样质量统计（每秒清零打印一次） ----------------
static volatile uint32_t g_dt_min = 0xFFFFFFFF, g_dt_max = 0;
static volatile uint32_t g_dt_sum = 0, g_dt_n = 0;
static volatile uint32_t g_last_us = 0;
static volatile uint32_t g_hz_count = 0;
static uint32_t g_sampleCost = 0;   // 单次采齐 6 路 ADC 的实测耗时（µs），setup 里测一次

const uint32_t SEND_PERIOD_US = 1000000UL / TELEMETRY_HZ;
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

static uint8_t readButtons() {
  uint8_t b = 0;
  if (digitalRead(PIN_BTN_A) == LOW) b |= 0x01;
  if (digitalRead(PIN_BTN_B) == LOW) b |= 0x02;
  if (digitalRead(PIN_BTN_C) == LOW) b |= 0x04;
  return b;
}

// ---------------- 采样回调（esp_timer 任务上下文，非中断） ----------------
// 只做三件事：读 6 路 ADC、滤波映射、写环形缓冲。不打印、不联网、不阻塞。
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

  js_filter_update(&g_filt, raw, g_alpha);

  JsAxes ax;
  js_map(&g_filt, &g_cal, &g_cfg, &ax);
  ax.buttons = readButtons();

  uint32_t wr = g_wr;
  if (wr - g_rd >= RING_CAP) {
    g_drop++;                       // 主循环跟不上时丢新样本，计数上报
  } else {
    SampleRec *r = &g_ring[wr & (RING_CAP - 1)];
    r->t_us    = now;
    r->x       = ax.x;
    r->y       = ax.y;
    r->x2      = ax.x2;
    r->y2      = ax.y2;
    r->trig    = ax.trig;
    r->buttons = ax.buttons;
    float v = g_filt.vbat * VBAT_DIVIDER / 100.0f;
    r->vbat = (uint8_t)(v > 255.0f ? 255.0f : (v < 0.0f ? 0.0f : v));
    for (int i = 0; i < 6; i++) r->raw[i] = raw[i];
    __sync_synchronize();
    g_wr = wr + 1;
  }
  g_hz_count++;
}

// ---------------- 初始化 ----------------
void setup() {
  // USB 复合设备：先注册各功能，再统一启动（官方 CompositeDevice 示例的顺序）
  Gamepad.begin();
  USB.begin();
  Serial.begin(115200);
  delay(300);

  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);
  // 注：core 3.3.10（ESP32-S3）没有 analogSetClockDiv()，ADC 采样窗口无法从这一层加长。
  // 高阻源（10 kΩ 电位器）串扰的下一步只能走硬件：ADC 引脚对 GND 并 100 nF。
  pinMode(PIN_BTN_A, INPUT_PULLUP);
  pinMode(PIN_BTN_B, INPUT_PULLUP);
  pinMode(PIN_BTN_C, INPUT_PULLUP);

  // 处理参数：满量程、死区、扳机定义
  g_cfg.adc_max_mv      = ADC_MAX_MV;
  g_cfg.joy_deadzone_mv = DEADZONE_MV;
  g_cfg.trig_dead_mv    = TRIGGER_DEAD_MV;
  g_cfg.trig_full       = (float)TRIGGER_FULL;
  g_cfg.trig_invert     = TRIGGER_INVERT;

  g_cal.trig_center_mv   = TRIGGER_CENTER_MV;
  g_cal.trig_span_pos_mv = (float)TRIGGER_SPAN_MV;
  g_cal.trig_span_neg_mv = (float)TRIGGER_SPAN_NEG_MV;

  g_alpha = js_alpha_from_tau(FILTER_TAU_MS, (float)SAMPLE_HZ);

  // 上电标定：取 20 次平均作中位初值，避免上电瞬间抖动带偏
  float sx = 0, sy = 0, sx2 = 0, sy2 = 0;
  for (int i = 0; i < 20; i++) {
    sx  += readMvStable(PIN_JOY_X);
    sy  += readMvStable(PIN_JOY_Y);
    sx2 += readMvStable(PIN_JOY2_X);
    sy2 += readMvStable(PIN_JOY2_Y);
    delay(5);
  }
  g_cal.off_x  = sx  / 20.0f;
  g_cal.off_y  = sy  / 20.0f;
  g_cal.off_x2 = sx2 / 20.0f;
  g_cal.off_y2 = sy2 / 20.0f;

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
  WiFi.softAP(WIFI_SSID, WIFI_PASS);
  udp.begin(UDP_PORT);

  pkt.magic = PACKET_MAGIC;
  pkt.id    = DEVICE_ID;

  Serial.printf("# DWGC joystick v0.7 | S3 | Fs=%d Hz Fp=%d Hz | alpha=%.3f tau=%.1f ms Gd=%.1f ms\r\n",
                SAMPLE_HZ, TELEMETRY_HZ, g_alpha, FILTER_TAU_MS,
                js_group_delay_ms(g_alpha, (float)SAMPLE_HZ));
  Serial.printf("# center L=%.0f/%.0f R=%.0f/%.0f T=%.0f mV | sample_cost=%lu us | AP=%s IP=%s\r\n",
                g_cal.off_x, g_cal.off_y, g_cal.off_x2, g_cal.off_y2,
                g_cal.trig_center_mv, (unsigned long)cost,
                WIFI_SSID, WiFi.softAPIP().toString().c_str());
  Serial.println("# t_us,x,y,x2,y2,trig,btn,vbat,seq");
  tLastStat = millis();
}

// ---------------- 主循环：只负责上报、HID、统计、指令 ----------------
void loop() {
  uint32_t now = (uint32_t)micros();

  if (now - tLastSend >= SEND_PERIOD_US) {
    uint32_t wr = g_wr, rd = g_rd;

    if (wr != rd) {
      SampleRec s = g_ring[(wr - 1) & (RING_CAP - 1)];  // 取最新一帧，保证延迟最低
      g_rd = wr;
      tLastSend = now;
      pkt.seq     = seq++;
      pkt.x       = s.x;
      pkt.y       = s.y;
      pkt.x2      = s.x2;
      pkt.y2      = s.y2;
      pkt.trig    = s.trig;
      pkt.buttons = s.buttons;
      pkt.vbat    = s.vbat;

      // UDP 上报（16 B，100 帧/s = 1.6 kB/s）
      udp.beginPacket(HOST_IP, UDP_PORT);
      udp.write((uint8_t *)&pkt, PACKET_SIZE);
      udp.endPacket();

#if HID_ENABLE
      // HID 手柄：值变化就发，不变时按心跳补发
      static int8_t hx = 0, hy = 0, hz = 0, hrz = 0, htrig = 0;
      static uint32_t tLastHid = 0;
      static bool hidSent = false;
      int8_t nx = js_to_hid(s.x,    JS_AXIS_FULL);
      int8_t ny = js_to_hid(s.y,    JS_AXIS_FULL);
      int8_t nz = js_to_hid(s.x2,   JS_AXIS_FULL);
      int8_t nrz= js_to_hid(s.y2,   JS_AXIS_FULL);
      int8_t nt = js_to_hid(s.trig, TRIGGER_FULL);
      uint32_t btns = 0;
      if (s.buttons & 0x01) btns |= (1UL << BUTTON_A);
      if (s.buttons & 0x02) btns |= (1UL << BUTTON_B);
      if (s.buttons & 0x04) btns |= (1UL << BUTTON_C);

      bool changed = (nx != hx) || (ny != hy) || (nz != hz) || (nrz != hrz) || (nt != htrig);
      if (!hidSent || changed || (millis() - tLastHid) >= HID_HEARTBEAT_MS) {
        Gamepad.send(nx, ny, nz, nrz, nt, 0, HAT_CENTER, btns);
        hx = nx; hy = ny; hz = nz; hrz = nrz; htrig = nt;
        tLastHid = millis();
        hidSent = true;
      }
#endif

      // CSV 半速打印（50 Hz）；缓冲区不足时跳过该行，避免阻塞主循环连带拖慢采样
      // 注意：USB CDC 的发送缓冲只有 64 B，判据不能写 >80，否则永远进不去
      if (csvOn && (seq & 1) && Serial.availableForWrite() >= 48) {
        Serial.printf("%lu,%d,%d,%d,%d,%d,%u,%u,%u\r\n",
                      (unsigned long)s.t_us, s.x, s.y, s.x2, s.y2, s.trig,
                      s.buttons, s.vbat, pkt.seq);
      }
    } else if (now - tLastSend > SEND_PERIOD_US * 4) {
      tLastSend = now;   // 无新样本时防止时间戳停滞导致突然连发
    }
  }

  // 每秒打印一次采样质量：实际频率、抖动、丢样数
  if (millis() - tLastStat >= 1000) {
    tLastStat = millis();
    uint32_t n = g_dt_n;
    uint32_t avg = n ? (g_dt_sum / n) : 0;
    Serial.printf("# hz=%lu dt_us min=%lu avg=%lu max=%lu cost=%lu drop=%lu\r\n",
                  (unsigned long)g_hz_count,
                  (unsigned long)(g_dt_min == 0xFFFFFFFF ? 0 : g_dt_min),
                  (unsigned long)avg, (unsigned long)g_dt_max,
                  (unsigned long)g_sampleCost,
                  (unsigned long)g_drop);
    g_hz_count = 0;
    g_dt_n = 0; g_dt_sum = 0;
    g_dt_min = 0xFFFFFFFF; g_dt_max = 0;
  }

  // 串口指令：c=重标中位，q=开/关 CSV，i=网络信息
  while (Serial.available()) {
    char c = Serial.read();
    if (c == 'c') {
      uint32_t wr = g_wr;
      if (wr != g_rd) {
        SampleRec s = g_ring[(wr - 1) & (RING_CAP - 1)];
        g_cal.off_x  = s.raw[0];
        g_cal.off_y  = s.raw[1];
        g_cal.off_x2 = s.raw[2];
        g_cal.off_y2 = s.raw[3];
        Serial.printf("# calibrated center L=%.0f/%.0f R=%.0f/%.0f mV\r\n",
                      g_cal.off_x, g_cal.off_y, g_cal.off_x2, g_cal.off_y2);
      }
    } else if (c == 'q') {
      csvOn = !csvOn;
      Serial.printf("# csv=%s\r\n", csvOn ? "on" : "off");
    } else if (c == 'i') {
      Serial.printf("# IP=%s clients=%d heap=%lu\r\n",
                    WiFi.softAPIP().toString().c_str(),
                    WiFi.softAPgetStationNum(),
                    (unsigned long)ESP.getFreeHeap());
    }
  }
}
