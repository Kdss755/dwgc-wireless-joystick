/* 电量分压接线检测 —— 只读 GPIO5，不驱动任何外部电路
 *
 * 正确接法（见 docs/接线表.md 第 43 行）：
 *   板子 5V(VBUS) ---[1k]---+---[1k]--- GND
 *                          |
 *                       GPIO5
 *   中点电压应为 5V x 1k/(1k+1k) = 2.5V，且源阻抗只有 500 欧，非常稳定。
 *
 * 三档探测的意义：
 *   plain  无上下拉      -> 真实中点电压
 *   pull   内上拉 45k    -> 若有 1k 到 5V，电压会被抬高；若分压正常，几乎不变
 *   down   内下拉 45k    -> 若有 1k 到 GND，电压会被拉低；若分压正常，几乎不变
 *   分压正常时三档都稳在 2500 附近 = 唯一"正确"的指纹
 *
 * 判据：
 *   ~2500 且三档稳定     -> OK_5V      上端接的是 5V，正确
 *   ~1650 且三档稳定     -> OK_3V3     上端接的是 3V3，vbat 会恒为 33
 *   ~0    且三档稳定     -> SHORT_GND  中点短到 GND（或下端没接上端也没接）
 *   >3200                -> DANGER      上端直连而分压缺失，立即断电
 *   三档剧烈变化          -> FLOATING   中点悬空，电阻没串起来
 */

static const int PIN_ADC = 5;
static const int N_WIN   = 24;     // 窗口采样次数

static int sampleMode(int mode, int* outMin, int* outMax) {
  pinMode(PIN_ADC, mode);
  delay(60);                       // 等外部 RC 稳定（分压源阻抗 500R，很快）
  int v[N_WIN];
  int lo = 5000, hi = -1;
  for (int i = 0; i < N_WIN; i++) {
    v[i] = analogReadMilliVolts(PIN_ADC);
    if (v[i] < lo) lo = v[i];
    if (v[i] > hi) hi = v[i];
    delay(20);
  }
  for (int i = 1; i < N_WIN; i++) {  // 插入排序取中位
    int k = v[i], j = i - 1;
    while (j >= 0 && v[j] > k) { v[j + 1] = v[j]; j--; }
    v[j + 1] = k;
  }
  *outMin = lo;
  *outMax = hi;
  return v[N_WIN / 2];
}

void setup() {
  Serial.begin(115200);
  delay(400);
  Serial.println("# PowerCheck  adc=GPIO5  正确值应约 2500mV (5V 经 1k:1k)");
  Serial.println("# mode: plain / pull(45k上拉) / down(45k下拉)");
}

void loop() {
  int pLo, pHi, uLo, uHi, dLo, dHi;
  int plain = sampleMode(INPUT,        &pLo, &pHi);
  int pull  = sampleMode(INPUT_PULLUP, &uLo, &uHi);
  int down  = sampleMode(INPUT_PULLDOWN, &dLo, &dHi);

  int maxSpan = pHi - pLo;
  if (uHi - uLo > maxSpan) maxSpan = uHi - uLo;
  if (dHi - dLo > maxSpan) maxSpan = dHi - dLo;

  const char* tag;
  if (plain > 3200)                    tag = "DANGER_直连断电";
  else if (maxSpan > 600)              tag = "FLOATING_悬空";
  else if (plain > 2250 && plain < 2750) tag = "OK_5V";
  else if (plain > 1400 && plain < 1900) tag = "OK_3V3_口径不符";
  else if (plain < 120)                tag = "SHORT_GND";
  else                                 tag = "OTHER";

  // vbat 按固件口径 x2 还原（0.1V 单位）
  int vbat = plain * 2 / 100;

  Serial.printf("plain=%4d[%4d-%4d] pull=%4d down=%4d span=%3d vbat=%3d %s\n",
                plain, pLo, pHi, pull, down, maxSpan, vbat, tag);
}
