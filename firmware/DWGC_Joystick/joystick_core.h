/* ============================================================
 * joystick_core —— 与平台无关的摇杆处理核心
 *
 * 设计原则（这是本项目最该被追问的一层）：
 *   1) 不包含 Arduino / WiFi / FreeRTOS 任何头文件，只依赖 math.h
 *   2) 输入是 mV，输出是归一化轴值，中间没有任何全局状态
 *   3) 可在 PC 上用普通 C 编译器直接编译 + 单元测试
 *
 * 数据流：raw mV → 一阶低通 → 去中位 → 死区 → 归一化 → int16
 * 每个环节的常数都从结构体传入，固件与 PC 测试用同一份实现。
 * ============================================================ */
#ifndef JOYSTICK_CORE_H
#define JOYSTICK_CORE_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* 摇杆轴满量程（±2000，与 UDP 报文的 int16 轴值同一口径） */
#define JS_AXIS_FULL 2000

/* —— 配置：一次标定后不再变化 —— */
typedef struct {
    float adc_max_mv;       /* ADC 参考满量程，ESP32-S3 用 3300 mV */
    float joy_deadzone_mv;  /* 摇杆中位死区，mV */
    float trig_dead_mv;     /* 扳机中位死区，mV */
    float trig_full;        /* 扳机单侧输出幅值（1000 = 单侧满偏） */
    int   trig_invert;      /* 0 = 电压升高为正，1 = 反转 */
} JsConfig;

/* —— 标定：中位与实测跨度 —— */
typedef struct {
    float off_x, off_y, off_x2, off_y2;  /* 左 X/Y、右 X/Y 中位，mV */
    float trig_center_mv;                /* 扳机中位，mV */
    float trig_span_pos_mv;              /* 中位 → 正方向满偏的实测跨度 */
    float trig_span_neg_mv;              /* 中位 → 负方向满偏的实测跨度 */
} JsCalib;

/* —— 滤波器状态：只保存滤波后的 mV，不含任何硬件句柄 —— */
typedef struct {
    float x, y, x2, y2;  /* 四轴滤波后 mV */
    float trig;          /* 扳机滤波后 mV */
    float vbat;          /* 电源分压点滤波后 mV */
} JsFilter;

/* —— 输出：归一化轴值 —— */
typedef struct {
    int16_t x, y, x2, y2;  /* ±JS_AXIS_FULL */
    int16_t trig;          /* ±trig_full */
    uint8_t buttons;       /* bit0=A bit1=B bit2=C，由调用方填 */
} JsAxes;

/* 由时间常数反算一阶低通系数：alpha = 1 - exp(-Ts / tau) */
float js_alpha_from_tau(float tau_ms, float sample_hz);

/* 一阶低通的群延迟：Gd = (1 - alpha) / alpha * Ts，单位 ms。
   注意：这是离散域口径，与连续域时间常数 tau 是两个数，报告里必须写清用的是哪一个。 */
float js_group_delay_ms(float alpha, float sample_hz);

/* 用第一帧原始值把滤波器拉到当前姿态，避免上电从 0 爬升 */
void js_filter_reset(JsFilter *f, const float raw[6]);

/* 单步滤波。raw[6] 顺序：lx, ly, rx, ry, trig, vbat（均为 mV） */
void js_filter_update(JsFilter *f, const float raw[6], float alpha);

/* 摇杆单轴：去中位 → 死区 → 按该方向实际跨度归一化 → 截断 */
int16_t js_axis_out(float mv, float center_mv, float dead_mv,
                    float adc_max_mv, int16_t full);

/* 扳机：双向映射，中位为 0，两侧按各自实测跨度归一化 */
int16_t js_trigger_out(float mv, const JsCalib *c, const JsConfig *cfg);

/* 一次映射全部轴 */
void js_map(const JsFilter *f, const JsCalib *c, const JsConfig *cfg, JsAxes *out);

/* int16 轴值 → HID 手柄的 int8（±127）。HID 描述符是 8 位，这里必须显式降位。 */
int8_t js_to_hid(int16_t v, int16_t full);

#ifdef __cplusplus
}
#endif

#endif /* JOYSTICK_CORE_H */
