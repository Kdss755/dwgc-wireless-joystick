/* 模块硬件自检 v1 —— 只读探针，不改任何外设状态
 * 用途：在模块全部接好后，逐项确认"是否接上、是否响应、数值是否合理"。
 * 输出：115200 8N1，# 开头为一次性信息行，其余为 10 Hz 的 CSV 采样行。
 */

#include <Wire.h>

static const int P_X   = 1;   // 左摇杆 X  ADC1_CH0
static const int P_Y   = 2;   // 左摇杆 Y  ADC1_CH1
static const int P_X2  = 4;   // 右摇杆 X  ADC1_CH3
static const int P_Y2  = 6;   // 右摇杆 Y  ADC1_CH5
static const int P_T   = 7;   // 扳机      ADC1_CH6
static const int P_VB  = 5;   // 电量      ADC1_CH4
static const int B_A   = 18;
static const int B_B   = 21;
static const int B_C   = 47;
static const int I2C_SDA = 16;
static const int I2C_SCL = 17;

static unsigned long seq = 0;

void setup() {
  Serial.begin(115200);
  delay(400);

  Serial.printf("# chip=%s rev=%u cores=%u flash=%uKB psram=%uKB heap=%u\n",
                ESP.getChipModel(), ESP.getChipRevision(), ESP.getChipCores(),
                (unsigned)(ESP.getFlashChipSize() / 1024),
                (unsigned)(ESP.getPsramSize() / 1024), (unsigned)ESP.getFreeHeap());
  Serial.printf("# mac=%s sdk=%s\n", ESP.getEfuseMac() ? "ok" : "na", ESP.getSdkVersion());

  // I2C 总线扫描：能扫到 0x3C/0x3D 说明 OLED 供电与两根信号线都通
  Wire.begin(I2C_SDA, I2C_SCL);
  Wire.setClock(100000);
  int found = 0;
  for (uint8_t a = 0x08; a < 0x78; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      Serial.printf("# i2c 0x%02X\n", a);
      found++;
    }
  }
  Serial.printf("# i2c_total=%d\n", found);
  Wire.end();

  pinMode(B_A, INPUT_PULLUP);
  pinMode(B_B, INPUT_PULLUP);
  pinMode(B_C, INPUT_PULLUP);
  analogReadResolution(12);

  Serial.println("# seq,lx_raw,lx_mv,ly_raw,ly_mv,rx_raw,rx_mv,ry_raw,ry_mv,t_raw,t_mv,vb_raw,vb_mv,a,b,c,loop_us");
}

void loop() {
  static unsigned long t0 = 0;
  if (millis() - t0 < 100) return;
  t0 = millis();

  int lxr = analogRead(P_X), lyr = analogRead(P_Y);
  int rxr = analogRead(P_X2), ryr = analogRead(P_Y2);
  int tr  = analogRead(P_T), vbr = analogRead(P_VB);
  int lxm = analogReadMilliVolts(P_X), lym = analogReadMilliVolts(P_Y);
  int rxm = analogReadMilliVolts(P_X2), rym = analogReadMilliVolts(P_Y2);
  int tm  = analogReadMilliVolts(P_T), vbm = analogReadMilliVolts(P_VB);
  int a = digitalRead(B_A), b = digitalRead(B_B), c = digitalRead(B_C);

  Serial.printf("%lu,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%lu\n",
                seq++, lxr, lxm, lyr, lym, rxr, rxm, ryr, rym, tr, tm, vbr, vbm, a, b, c,
                (unsigned long)(micros()));
}
