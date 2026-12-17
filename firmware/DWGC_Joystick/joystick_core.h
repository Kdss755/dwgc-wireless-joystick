/* ============================================================
 * joystick_core —— 与平台无关的摇杆处理核心
 *
 * 设计原则（这是本项目最该被追问的一层）：
 *   1) 不包含 Arduino / WiFi / FreeRTOS 任何头文件，只依赖 math.h
 *   2) 输入是 mV，输出是归一化轴值，中间没有任何全局状态
 *   3) 可在 PC 上用普通 C 编译器直接编译 + 单元测试
 *
 * 数据流：raw mV → 3 点滑动平均 → 一阶低通 → 去中位 → 死区 → 归一化 → int16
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
    float adc_min_mv;       /* ADC 可读最低 mV，通常 0 */
    float adc_max_mv;       /* ADC 可读最高 mV：11 dB 实测饱和约 3100，不是理论 3300 */
    float center_ref_mv;    /* 标称中位（1650）。v0.8 起死区已在 mV 空间判定，此字段仅作记录 */
    float joy_deadzone_mv;  /* 环形死区半径（二维联合判定），mV */
    float curve_knee_norm;  /* 分段线性拐点，归一化半径 0..1；<=0 或 >=1 退化为单段 */
    float curve_low_gain;   /* 拐点处的输出幅度 0..1，决定内圈斜率（细调/快调分界） */
    float trig_dead_mv;     /* 扳机中位死区，mV */
    float trig_full;        /* 扳机单侧输出幅值（1000 = 单侧满偏） */
    int   trig_curve;       /* 0 = 扳机走线性（M10 要求线性度 ≤3%）；1 = 与摇杆同用两段折线 */
    int   trig_invert;      /* 0 = 电压升高为正，1 = 反转 */

    /* 四轴输出符号位掩码（v0.9.10）：bit0=左X bit1=左Y bit2=右X bit3=右Y，置 1 取反。
     * 放在映射最后一步统一处理，一处改动即覆盖 OLED / CSV / UDP / HID 全部出口，
     * 不需要动接线，也不需要重做中位标定（符号只翻方向，不改零点与跨度）。 */
    int   axis_inv;

    /* 任务书 1(5)：一键校准采到的每轴实测极值，顺序 lx, ly, rx, ry。
     * 器件个体差异主要体现在两端到不了理想值（有的只到 2900 / 只到 150），
     * 用实测端点替代标称量程，才能让"推到边"在游戏里真的等于满偏。
     * 跨度小于 JS_EXT_MIN_SPAN_MV 表示该轴没标定过，js_pair_out 自动退回 adc_min/adc_max。 */
    float ax_min_mv[4];
    float ax_max_mv[4];
} JsConfig;

/* 极值有效判据：实测跨度小于此值视为未标定（只剩噪声，用它会做出一个陡得没法玩的曲线） */
#define JS_EXT_MIN_SPAN_MV 200.0f

/* —— 标定：中位与实测跨度 —— */
typedef struct {
    float off_x, off_y, off_x2, off_y2;  /* 左 X/Y、右 X/Y 中位，mV */
    float trig_center_mv;                /* 扳机中位，mV */
    float trig_span_pos_mv;              /* 中位 → 正方向满偏的实测跨度 */
    float trig_span_neg_mv;              /* 中位 → 负方向满偏的实测跨度 */
} JsCalib;

/* —— 滤波器状态：只保存滤波后的 mV，不含任何硬件句柄 ——
 * v0.9.49：先做 3 点滑动平均（ma[c][0..2] 环形缓存，ma_idx 指向最新），再进一阶低通。 */
typedef struct {
    float x, y, x2, y2;  /* 四轴滤波后 mV */
    float trig;          /* 扳机滤波后 mV */
    float vbat;          /* 电源分压点滤波后 mV */
    float ma[6][3];      /* 六通道 3 点滑动平均环缓：lx,ly,rx,ry,trig,vbat */
    uint8_t ma_idx;      /* 最新样本所在槽位 0..2 */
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

/* 3 点滑动平均的群延迟：Gd_MA = (N - 1) / 2 * Ts，单位 ms（N=3、200 Hz 时为 5.0 ms）。
   组合滤波总群延迟 = Gd_MA + Gd_EMA。 */
float js_ma_group_delay_ms(float sample_hz);

/* 用第一帧原始值把滤波器拉到当前姿态（含 3 点均值缓存），避免上电从 0 爬升 */
void js_filter_reset(JsFilter *f, const float raw[6]);

/* 单步滤波：先 3 点滑动平均，再一阶低通 EMA。raw[6] 顺序：lx, ly, rx, ry, trig, vbat（mV） */
void js_filter_update(JsFilter *f, const float raw[6], float alpha);

/* 摇杆单轴：去中位 → 死区 → 按该方向实际跨度归一化 → 截断（保留给单轴场景） */
int16_t js_axis_out(float mv, float center_mv, float dead_mv,
                    float adc_max_mv, int16_t full);

/* 摇杆一对轴：环形死区 + 分段线性映射。
 * 与 js_axis_out 的区别：死区按二维半径联合判定（任务书要求的"圆形死区"），
 * 幅度走两段折线（内圈细调、外圈快调），方向角保持不变。
 * mx/my 为滤波后 mV，cx/cy 为各自中位。
 * pair：0 = 左杆（ax_*[0..1]），1 = 右杆（ax_*[2..3]），决定该对轴用哪组实测极值。 */
void js_pair_out(float mx, float my, float cx, float cy, int pair,
                 const JsConfig *cfg, int16_t *ox, int16_t *oy);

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
