/* I2C 总线扫描（DWGC 专用引脚：SDA=GPIO16，SCL=GPIO17）
 * 每 2 秒扫一次 0x01—0x7F，命中即打印地址；用于确认 OLED 是否在线。
 */

#include <Wire.h>

static const int I2C_SDA = 16;
static const int I2C_SCL = 17;

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("# i2c scan: SDA=16 SCL=17");
}

void loop() {
  Wire.begin(I2C_SDA, I2C_SCL);
  Wire.setClock(100000);

  int found = 0;
  Serial.print("scan:");
  for (uint8_t a = 1; a < 0x78; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      Serial.printf(" 0x%02X", a);
      found++;
    }
  }
  Serial.printf(" | total=%d\n", found);
  Wire.end();

  delay(2000);
}
