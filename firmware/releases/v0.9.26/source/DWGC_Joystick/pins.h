#line 1 "D:\\DWGC\\firmware\\DWGC_Joystick\\pins.h"
// ============================================================
// 无线体感游戏摇杆系统 —— 引脚定义（ESP32-S3 单主控）
// 规定：所有模拟量必须走 ADC1（GPIO1~GPIO10），ADC2 与 Wi-Fi 冲突
// 避开：GPIO0 / 3 / 45 / 46（strapping 与 JTAG 相关）
// 2026-12-01 按新版任务书重排：左右摇杆各两只 → 四轴 + 单路扳机 + 电量 = 6 路模拟。
// 2026-12-04 修正：OLED 的 I2C 回到 GPIO8/9 —— GPIO16 是板载 WS2812 灯的数据脚，原方案会撞车。
// ============================================================
#ifndef PINS_H
#define PINS_H

// —— 模拟输入（ADC1，6 路）——
// 通道映射依据《ESP32-S3 系列芯片技术规格书》v2.2「外设管脚分配」：
//   GPIO1→CH0  GPIO2→CH1  GPIO4→CH3  GPIO5→CH4  GPIO6→CH5  GPIO7→CH6
#define PIN_JOY_X   1   // 左摇杆 X  ADC1_CH0
#define PIN_JOY_Y   2   // 左摇杆 Y  ADC1_CH1
#define PIN_JOY2_X  4   // 右摇杆 X  ADC1_CH3
#define PIN_JOY2_Y  6   // 右摇杆 Y  ADC1_CH5
#define PIN_TRIGGER 7   // 扳机 = 第三只 KY-023 的 RY 轴 ADC1_CH6（双向 ±1000）
#define PIN_VBAT    5   // 电源电压检测 ADC1_CH4（1 kΩ×2 分压 1:1，读数 ×2）

// —— 数字输入（按键，全部内部上拉）——
// 需 10 路时依次往下排：18、21、47、48、10、11、12、13、14；后五路属 ADC2，只能做数字。
#define PIN_BTN_A 18  // 主按键 A
#define PIN_BTN_B 21  // 主按键 B
#define PIN_BTN_C 47  // 功能键 C（菜单 / 校准）

// —— OLED（I2C）——
// 2026-12-04 修正：GPIO16 是板载 WS2812 RGB 灯的数据脚（丝印 RGB / IO16，实测该脚
//   内部上拉只能抬到约 1340 mV，碰触会点亮灯），OLED SDA 接上去会互相干扰。
//   另外「把 I2C 从 8/9 挪到 16/17 以腾出 ADC1_CH7/CH8」这条理由本身不成立：
//   I2C 走的是数字功能，不消耗 ADC 通道，CH7/CH8 一直是空的。
//   所以回到 GPIO8/9（也是 ESP32-S3 的 Arduino 默认 I2C 脚）。
#define PIN_OLED_SDA 8
#define PIN_OLED_SCL 9

// —— 板载 WS2812 RGB 指示灯（任务书 1(6)：低电量提醒、无线异常本地提示）——
// 这块 S3 开发板的丝印是 RGB / IO16，用 ESP32 core 内置的 neopixelWrite() 驱动，
// 不需要额外装库。颜色约定见 .ino 里的 ledUpdate()：绿=正常、黄=断链、红=低电、紫=漂移。
#define PIN_RGB 16

// —— 原生 USB（HID 手柄，S3 内置）——
#define PIN_USB_DM 19
#define PIN_USB_DP 20

#endif // PINS_H
