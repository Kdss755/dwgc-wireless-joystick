#include <WiFi.h>

// 设置热点名称和密码（密码至少 8 位）
const char* ssid = "ESP32-S3_Hotspot";
const char* password = "12345678";

void setup() {
  Serial.begin(115200);
  delay(1000);

  Serial.println("\n正在启动热点...");

  // 1. 设置 WiFi 模式为 AP（Access Point）
  WiFi.mode(WIFI_AP);

  // 2. 启动热点
  // 参数：SSID, 密码, 信道(1-13), 是否隐藏(0), 最大连接数(4)
  bool result = WiFi.softAP(ssid, password, 1, 0, 4);

  if (result) {
    Serial.println("✅ 热点开启成功！");
    Serial.print("热点名称: ");
    Serial.println(ssid);
    Serial.print("热点密码: ");
    Serial.println(password);
    
    // 打印 ESP32-S3 作为网关的 IP 地址
    Serial.print("默认网关 IP: ");
    Serial.println(WiFi.softAPIP()); 
  } else {
    Serial.println("❌ 热点开启失败！");
  }
}

void loop() {
  // 每隔 5 秒打印一次当前连接到热点的设备数量
  static unsigned long lastPrint = 0;
  if (millis() - lastPrint > 5000) {
    lastPrint = millis();
    Serial.print("当前连接设备数: ");
    Serial.println(WiFi.softAPgetStationNum());
  }
}