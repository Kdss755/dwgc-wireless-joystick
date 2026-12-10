/* =====================================================================
 *  WifiDiag.ino —— ESP32-S3「热点能搜到、连不上」定位程序
 *  板子: ESP32-S3 (Arduino core 3.3.10, CDCOnBoot=cdc)
 *
 *  本版串口输出全部是纯 ASCII，避免串口助手按 GBK 解码导致乱码。
 *
 *  用法:
 *    1) 烧录 → 串口 115200 8N1 → 按一下板上 RST
 *    2) 第一行 ASCII-CHECK 若能读出来，说明波特率对，只是之前的编码设置问题
 *    3) 看 [boot] 的 #n: 每秒 +1、日志反复从 BOOT-SEP 重来 = 复位循环
 *    4) 手机/电脑各连一次，看 STA JOIN / STA DROP reason 码
 *    5) 整段日志拷出来
 *
 *  三种典型日志 → 结论:
 *    A. [boot] #n 每秒 +1，日志反复从 BOOT-SEP 重来
 *       → 板子在复位循环（3V3 稳压器过流打嗝），跟 WiFi 配置无关。
 *         把 TX_POWER_DBM 改成 11 重烧；仍复位就上独立供电/大电容。
 *    B. #1 一直是 1，但 DROP reason=15 或 204
 *       → 四次握手超时：密码/加密方式/信号太弱/信道不对。
 *    C. #1 一直是 1，连 JOIN 都没有
 *       → 对方根本没握上手：手机"无互联网自动切换"、频段偏好，
 *         或 AP 实际没广播（看 AP_START 有没有打出来）。
 * ===================================================================== */

#include <WiFi.h>
#include <esp_system.h>
#include <esp_wifi.h>
#include <esp_event.h>

// ------------------------- 可调参数 -------------------------
#define AP_SSID     "DWGC-AP"
#define AP_PASS     "dwgc1234"      // 至少 8 位，WPA2-PSK
#define AP_CHANNEL  1               // 1/6/11 里挑最空的
#define AP_MAX_CONN 4

// 80 = 20 dBm 满功率（峰值约 350 mA），2026-12-05 用过流保护复现复位
// 44 = 11 dBm 限功率（峰值约 200 mA），当时定位到的缓解措施
#define TX_POWER_DBM 20

// -----------------------------------------------------------
// RTC 内存：普通复位（含看门狗、掉电复位）不清零，用来数"启动了几次"
RTC_DATA_ATTR static uint32_t g_bootCount = 0;

static void printMac(const uint8_t* mac) {
  // 逐字节打，不依赖 printf 的 %02X 对齐
  char buf[18];
  snprintf(buf, sizeof(buf), "%02X:%02X:%02X:%02X:%02X:%02X",
           mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
  Serial.print(buf);
}

// ESP32 的断连原因码。重点看 15 / 204（握手超时）和 2 / 202（认证失败）
static const char* reasonName(int r) {
  switch (r) {
    case 2:   return "AUTH_EXPIRE";
    case 3:   return "AUTH_LEAVE";
    case 4:   return "ASSOC_EXPIRE";
    case 5:   return "ASSOC_TOOMANY";
    case 6:   return "NOT_AUTHED";
    case 7:   return "NOT_ASSOCED";
    case 8:   return "ASSOC_LEAVE";
    case 15:  return "4WAY_HANDSHAKE_TIMEOUT (pwd/cipher)";
    case 200: return "BEACON_TIMEOUT";
    case 201: return "NO_AP_FOUND";
    case 202: return "AUTH_FAIL";
    case 203: return "ASSOC_FAIL";
    case 204: return "HANDSHAKE_TIMEOUT (weak signal)";
    case 205: return "CONNECTION_FAIL";
    default:  return "OTHER";
  }
}

static const char* resetReasonName(esp_reset_reason_t r) {
  switch (r) {
    case ESP_RST_POWERON:  return "POWERON  (supply cut / re-plug)";
    case ESP_RST_BROWNOUT: return "BROWNOUT (voltage sag)";
    case ESP_RST_PANIC:    return "PANIC    (crash)";
    case ESP_RST_INT_WDT:  return "INT_WDT";
    case ESP_RST_TASK_WDT: return "TASK_WDT";
    case ESP_RST_SW:       return "SW reset";
    case ESP_RST_EXT:      return "EXT pin";
    case ESP_RST_DEEPSLEEP:return "DEEPSLEEP wake";
    default:               return "UNKNOWN";
  }
}

// WiFi / IP 事件回调：连上、断开、拿到 IP 全在这里打出来
static void onWifiEvent(void* arg, esp_event_base_t base, int32_t id, void* data) {
  if (base == WIFI_EVENT) {
    switch (id) {
      case WIFI_EVENT_AP_START:
        Serial.println("[evt] AP_START  beacon on");
        break;
      case WIFI_EVENT_AP_STACONNECTED: {
        auto* e = (wifi_event_ap_staconnected_t*)data;
        Serial.print("[evt] STA JOIN   mac=");
        printMac(e->mac);
        Serial.printf(" aid=%d\n", e->aid);
        break;
      }
      case WIFI_EVENT_AP_STADISCONNECTED: {
        auto* e = (wifi_event_ap_stadisconnected_t*)data;
        Serial.print("[evt] STA DROP   mac=");
        printMac(e->mac);
        Serial.printf(" reason=%d %s\n", e->reason, reasonName(e->reason));
        break;
      }
      default:
        Serial.printf("[evt] wifi event id=%d\n", (int)id);
        break;
    }
  } else if (base == IP_EVENT && id == IP_EVENT_AP_STAIPASSIGNED) {
    auto* e = (ip_event_ap_staipassigned_t*)data;
    Serial.printf("[evt] DHCP OK    ip=%s\n", IPAddress(e->ip.addr).toString().c_str());
  }
}

void setup() {
  // 第一件事就把启动次数 +1，这样哪怕后面立刻复位也能留下痕迹
  g_bootCount++;

  Serial.begin(115200);
  delay(500);

  // 先自报家门，避免和 WifiCheck 搞混（WifiCheck 打的是中文，没有方括号标签）
  Serial.println();
  Serial.println("##### SKETCH: WifiDiag.ino (ASCII build) #####");

  // 第一行必须是纯 ASCII：能读出来说明波特率对，之前的乱码是编码设置问题
  Serial.println("ASCII-CHECK 0123456789 abcdefghijklmnopqrstuvwxyz");
  Serial.println("===== BOOT-SEP =====");
  Serial.printf("[boot] #%lu  reason=%d %s  uptime=%lums\n",
                (unsigned long)g_bootCount,
                (int)esp_reset_reason(),
                resetReasonName(esp_reset_reason()),
                (unsigned long)millis());
  Serial.printf("[chip] %s  cores=%d  heap=%lu\n",
                ESP.getChipModel(), ESP.getChipCores(), (unsigned long)ESP.getFreeHeap());

  // ---- 1) 先把驱动拉起来：mode() 内部会 esp_wifi_start()，并创建默认事件循环 ----
  WiFi.mode(WIFI_AP);
  WiFi.setTxPower((wifi_power_t)(TX_POWER_DBM * 4));   // 单位 0.25 dBm

  // ---- 2) 默认事件循环已存在，这时候注册才有效 ----
  // 2026-12-09：原来在 mode() 之前注册，循环还没建，注册失败且没人查返回值；
  // mode() 之后再注册，并把返回值打出来。
  esp_err_t ev1 = esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, onWifiEvent, nullptr);
  esp_err_t ev2 = esp_event_handler_register(IP_EVENT, IP_EVENT_AP_STAIPASSIGNED, onWifiEvent, nullptr);
  Serial.printf("[evt] handler register: wifi=0x%x ip=0x%x\n", (unsigned)ev1, (unsigned)ev2);

  // ---- 3) 熄一次再开：让 AP_START 在回调已就位的情况下重新发一遍 ----
  // 同时验证"驱动卡在某个状态、重新 init 能否恢复"。
  WiFi.mode(WIFI_OFF);
  delay(500);
  WiFi.mode(WIFI_AP);
  WiFi.setTxPower((wifi_power_t)(TX_POWER_DBM * 4));
  bool ok = WiFi.softAP(AP_SSID, AP_PASS, AP_CHANNEL, 0, AP_MAX_CONN);
  Serial.printf("[ap] softAP(\"%s\") -> %s (after full restart)\n", AP_SSID, ok ? "OK" : "FAIL");

  // 回读驱动里真正的状态：配置值不等于生效值
  wifi_config_t conf;
  if (esp_wifi_get_config(WIFI_IF_AP, &conf) == ESP_OK) {
    Serial.printf("[ap] readback ssid=\"%s\" ch=%d auth=%d maxconn=%d\n",
                  (char*)conf.ap.ssid, conf.ap.channel,
                  (int)conf.ap.authmode, (int)conf.ap.max_connection);
  }
  uint8_t primary = 0;
  wifi_second_chan_t second = WIFI_SECOND_CHAN_NONE;
  esp_wifi_get_channel(&primary, &second);
  int8_t maxTx = 0;
  esp_wifi_get_max_tx_power(&maxTx);
  Serial.printf("[ap] channel=%d  txpower=%.2fdBm\n", primary, maxTx / 4.0);

  // 注意：WiFi.macAddress() 读的是 STA 网卡，AP-only 模式下未启动会返回全 0，
  // 不能当"MAC 没烧"的证据。AP 的 MAC 要读 softAPmacAddress() 或 WIFI_IF_AP。
  uint8_t apmac[6] = {0};
  esp_err_t macErr = esp_wifi_get_mac(WIFI_IF_AP, apmac);
  Serial.printf("[ap] ip=%s  ap-mac=%s  (esp_wifi_get_mac=0x%x)\n",
                WiFi.softAPIP().toString().c_str(),
                WiFi.softAPmacAddress().c_str(), (unsigned)macErr);
  Serial.println("===== WAIT-FOR-CLIENT =====");
}

void loop() {
  static unsigned long tPrint = 0;
  if (millis() - tPrint >= 2000) {
    tPrint = millis();
    Serial.printf("[beat] up=%lus boot#=%lu sta=%d heap=%lu\n",
                  millis() / 1000, (unsigned long)g_bootCount,
                  WiFi.softAPgetStationNum(), (unsigned long)ESP.getFreeHeap());

    // 把已连上的 station 逐个打 RSSI：
    // -40 以内很棒，-60 一般，-75 以下基本是天线没接/被金属挡住
    wifi_sta_list_t list;
    if (esp_wifi_ap_get_sta_list(&list) == ESP_OK && list.num > 0) {
      for (int i = 0; i < list.num && i < ESP_WIFI_MAX_CONN_NUM; i++) {
        Serial.print("       sta rssi=");
        Serial.print((int)list.sta[i].rssi);
        Serial.print("dBm mac=");
        printMac(list.sta[i].mac);
        Serial.println();
      }
    }
  }
}
