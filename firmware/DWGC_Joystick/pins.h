// ============================================================
// 无线体感游戏摇杆系统 —— 引脚定义（ESP32-S3 单主控）
// 规定：所有模拟量必须走 ADC1（GPIO1~GPIO10），ADC2 与 Wi-Fi 冲突
// 避开：GPIO0 / 3 / 45 / 46（strapping 与 JTAG 相关）
// 2026-12-01 按新版任务书重排：左右摇杆各两只 → 四轴 + 单路扳机 + 电量 = 6 路模拟，
//   I2C 从 GPIO8/9 挪到 GPIO16/17，腾出 ADC1_CH7、CH8。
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

// —— OLED（I2C，从 GPIO8/9 挪开以腾出模拟通道）——
#define PIN_OLED_SDA 16
#define PIN_OLED_SCL 17

// —— 原生 USB（HID 手柄，S3 内置）——
#define PIN_USB_DM 19
#define PIN_USB_DP 20

#endif // PINS_H
