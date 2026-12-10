// WifiCheck v2 —— AP 关联诊断固件（纯 ASCII 输出）
// 用途：判断 softAP "softap=1 但扫不到" 到底是发射功率撑不住，还是射频损坏。
//
// 与 v1 的区别：
//   1. 用 AP_STA 模式开热点，扫描不会把 AP 拆掉（v1 先开 AP 再扫描，扫描期间 AP 被打断）；
//   2. 不再写死 8.5 dBm，四档功率做成串口指令，一次烧录即可全程切换；
//   3. 每 3 秒打印一次状态行，便于外部同步观察。
//
// 串口指令（115200 8N1，不勾"发送新行"）：
//   a = 8.5 dBm    b = 11 dBm    c = 15 dBm    d = 19.5 dBm
//   x = 重新扫描   r = 重启热点
//
// 2026-12-09

#include <WiFi.h>

static const char* SSID = "ESP32-S3_Hotspot";
static const char* PASS = "12345678";
static const int   CH   = 1;

void applyPower(wifi_power_t p, const char* tag) {
  WiFi.setTxPower(p);
  Serial.printf("# txp: %.2f dBm (%s)\n", WiFi.getTxPower() / 4.0f, tag);
}

void doScan() {
  int n = WiFi.scanNetworks();
  Serial.printf("# scan: %d\n", n);
  for (int i = 0; i < n && i < 10; i++) {
    Serial.printf("#   %d) %s  %d dBm  ch=%d\n", i + 1,
                  WiFi.SSID(i).c_str(),
                  (int)WiFi.RSSI(i),
                  (int)WiFi.channel(i));
  }
  WiFi.scanDelete();
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println();
  Serial.println("# WifiCheck v2  ap-assoc-test  2026-12-09");
  Serial.println("# cmd: a=8.5  b=11  c=15  d=19.5  x=scan  r=restart");

  WiFi.mode(WIFI_AP_STA);
  WiFi.setSleep(false);
  bool ok = WiFi.softAP(SSID, PASS, CH, 0, 4);
  Serial.printf("# softap: ok=%d  ssid=%s  ch=%d  ip=%s\n",
                (int)ok, SSID, CH, WiFi.softAPIP().toString().c_str());

  applyPower(WIFI_POWER_8_5dBm, "boot default");
  delay(800);
  doScan();
}

void loop() {
  static unsigned long last = 0;
  if (millis() - last > 3000) {
    last = millis();
    Serial.printf("# st: txp=%.2f dBm  clients=%d  heap=%lu  up=%lu s\n",
                  WiFi.getTxPower() / 4.0f,
                  WiFi.softAPgetStationNum(),
                  (unsigned long)ESP.getFreeHeap(),
                  millis() / 1000UL);
  }

  while (Serial.available()) {
    int c = Serial.read();
    switch (c) {
      case 'a': applyPower(WIFI_POWER_8_5dBm,  "a"); break;
      case 'b': applyPower(WIFI_POWER_11dBm,   "b"); break;
      case 'c': applyPower(WIFI_POWER_15dBm,   "c"); break;
      case 'd': applyPower(WIFI_POWER_19_5dBm, "d"); break;
      case 'x': doScan(); break;
      case 'r':
        WiFi.softAPdisconnect(true);
        delay(300);
        Serial.printf("# restart: ok=%d\n",
                      (int)WiFi.softAP(SSID, PASS, CH, 0, 4));
        break;
      default: break;
    }
  }
}
