/* ============================================================
 * joystick_core.c —— 与平台无关的摇杆处理核心（纯 C，无 Arduino 依赖）
 * 见 joystick_core.h 的设计说明。
 * ============================================================ */
#include "joystick_core.h"
#include <math.h>

/* 前向声明：js_pair_out() 定义在 curve_apply() 之前 */
static float curve_apply(float t, const JsConfig *cfg);

float js_alpha_from_tau(float tau_ms, float sample_hz) {
    if (tau_ms <= 0.0f || sample_hz <= 0.0f) return 1.0f;  /* 退化时不过滤 */
    float ts_ms = 1000.0f / sample_hz;
    float alpha = 1.0f - expf(-ts_ms / tau_ms);
    if (alpha < 0.0f) alpha = 0.0f;
    if (alpha > 1.0f) alpha = 1.0f;
    return alpha;
}
float js_group_delay_ms(float alpha, float sample_hz) {
    if (alpha <= 0.0f) return 0.0f;
    if (sample_hz <= 0.0f) return 0.0f;
    float ts_ms = 1000.0f / sample_hz;
    return ((1.0f - alpha) / alpha) * ts_ms;
}
float js_ma_group_delay_ms(float sample_hz) {
    if (sample_hz <= 0.0f) return 0.0f;
    float ts_ms = 1000.0f / sample_hz;
    return 0.5f * (3.0f - 1.0f) * ts_ms;   /* 3 点因果均值：(N-1)/2 * Ts = 5 ms @200Hz */
}
void js_filter_reset(JsFilter *f, const float raw[6]) {
    for (int c = 0; c < 6; c++) {
        f->ma[c][0] = raw[c];
        f->ma[c][1] = raw[c];
        f->ma[c][2] = raw[c];
    }
    f->ma_idx = 0;
    f->x    = raw[0];
    f->y    = raw[1];
    f->x2   = raw[2];
    f->y2   = raw[3];
    f->trig = raw[4];
    f->vbat = raw[5];
}

void js_filter_update(JsFilter *f, const float raw[6], float alpha) {
    float *st[6] = { &f->x, &f->y, &f->x2, &f->y2, &f->trig, &f->vbat };
    f->ma_idx = (uint8_t)((f->ma_idx + 1u) % 3u);
    for (int c = 0; c < 6; c++) {
        f->ma[c][f->ma_idx] = raw[c];
        float avg = (f->ma[c][0] + f->ma[c][1] + f->ma[c][2]) * (1.0f / 3.0f);
        *st[c] = alpha * avg + (1.0f - alpha) * (*st[c]);
    }
}

int16_t js_axis_out(float mv, float center_mv, float dead_mv,
                    float adc_max_mv, int16_t full) {
    float d = mv - center_mv;
    if (fabsf(d) < dead_mv) return 0;

    /* 两个方向的可用行程不同：向上只剩 adc_max - center，向下只有 center。
     * 分母同样扣掉死区，否则满偏到不了 full（扣 120 时只剩 91.7%）。 */
    float span = (d > 0.0f) ? (adc_max_mv - center_mv) : center_mv;
    span -= dead_mv;
    if (span < 1.0f) return 0;                    /* 防除零：中位填错时的兜底 */

    float v = ((d > 0.0f ? d : -d) - dead_mv) / span * (float)full;
    if (d < 0.0f) v = -v;
    if (v >  (float)full) v =  (float)full;
    if (v < -(float)full) v = -(float)full;
    return (int16_t)(v >= 0.0f ? (v + 0.5f) : (v - 0.5f));
}

/* 环形死区必须是 mV 空间里的真圆，不能在归一化空间判。
 *
 * 原因：ADC 量程是 0—3100 mV、中位 1650 mV，正向只剩 1450 mV 行程、负向有 1650 mV，
 * 天然不对称（这是物理事实，不是参数问题）。若先按归一化再判 r≤dz：
 *   正向 75 mV → 75/1450 = 0.0517；负向 75 mV → 75/1650 = 0.0455。
 * 同一个 dz 阈值在负向就等于 85 mV，死区被拉成椭圆/水滴形，与任务书 3(2)
 * 「圆形死区」不符。所以在 mV 空间做 dx²+dy² 与半径比较，得到物理意义上的圆。
 *
 * 满偏与曲线仍在"沿方向的物理行程"上做：算出该方向上两轴谁先到边（r_max），
 * t=(r_mv-dz)/(r_max-dz) 天然落在 0..1，两端均可精确到达满量程，
 * 且方向角直接取 mV 空间单位矢量，推到任何方向都不偏转。 */

/* 取某一轴的实测边界：标定过的用实测极值，没标定过的退回 ADC 标称量程。
 * 任务书 1(5) 要"补偿器件个体差异"——10 kΩ 电位器两端往往到不了 0/3100，
 * 用标称量程算跨度会让推到边只剩 85%，用实测端点才真是满偏。 */
static void axis_bounds(const JsConfig *cfg, int i, float *lo, float *hi) {
    float l = cfg->ax_min_mv[i];
    float h = cfg->ax_max_mv[i];
    if (h - l >= JS_EXT_MIN_SPAN_MV) {
        *lo = l;
        *hi = h;
    } else {
        *lo = cfg->adc_min_mv;
        *hi = cfg->adc_max_mv;
    }
}

void js_pair_out(float mx, float my, float cx, float cy, int pair,
                 const JsConfig *cfg, int16_t *ox, int16_t *oy) {
    *ox = 0;
    *oy = 0;
    if (pair < 0 || pair > 1) pair = 0;                 /* 防越界 */

    float dx = mx - cx;
    float dy = my - cy;
    float r  = sqrtf(dx * dx + dy * dy);
    float dz = cfg->joy_deadzone_mv;
    if (dz < 0.0f) dz = 0.0f;
    if (r <= dz) return;                                /* 圆内整体归零 */

    /* 单位方向（mV 空间），用于算该方向的物理可用行程 */
    float ux = dx / r;
    float uy = dy / r;

    float xlo, xhi, ylo, yhi;
    axis_bounds(cfg, pair * 2,     &xlo, &xhi);
    axis_bounds(cfg, pair * 2 + 1, &ylo, &yhi);

    /* 两轴各自"沿该方向走到实测边界"的距离，取先到的那个 */
    float sx, sy;
    if      (ux >  1e-6f) sx = (xhi - cx) / ux;
    else if (ux < -1e-6f) sx = (cx - xlo) / (-ux);
    else                  sx = 1e9f;                    /* 该轴不动，不构成边界 */
    if      (uy >  1e-6f) sy = (yhi - cy) / uy;
    else if (uy < -1e-6f) sy = (cy - ylo) / (-uy);
    else                  sy = 1e9f;
    float r_max = (sx < sy) ? sx : sy;
    if (r_max <= dz + 1.0f) return;                     /* 行程比死区还小：配置有误 */

    float t = (r - dz) / (r_max - dz);                  /* 0..1，两端精确 */
    if (t > 1.0f) t = 1.0f;
    float mag = curve_apply(t, cfg) * (float)JS_AXIS_FULL;

    /* 方向不变，只按曲线改幅度；对角推到底时每轴 70.7%、合成矢量才满偏 */
    float vx = ux * mag;
    float vy = uy * mag;
    if (vx >  (float)JS_AXIS_FULL) vx =  (float)JS_AXIS_FULL;
    if (vx < -(float)JS_AXIS_FULL) vx = -(float)JS_AXIS_FULL;
    if (vy >  (float)JS_AXIS_FULL) vy =  (float)JS_AXIS_FULL;
    if (vy < -(float)JS_AXIS_FULL) vy = -(float)JS_AXIS_FULL;

    *ox = (int16_t)(vx >= 0.0f ? vx + 0.5f : vx - 0.5f);
    *oy = (int16_t)(vy >= 0.0f ? vy + 0.5f : vy - 0.5f);
}

/* 两段折线：输入 t∈0..1 → 输出 0..1；t = knee 处输出 low_gain。
 * 内圈斜率 = low_gain/knee（小 → 细调），外圈斜率 = (1-low_gain)/(1-knee)（大 → 快调）。
 * 两端固定为 (0,0) 与 (1,1)，所以满偏仍然到满量程，不损失行程。 */
static float curve_apply(float t, const JsConfig *cfg) {
    float k = cfg->curve_knee_norm;
    float g = cfg->curve_low_gain;
    if (t <= 0.0f) return 0.0f;
    if (t >= 1.0f) return 1.0f;
    if (k <= 0.01f || k >= 0.99f) return t;        /* 拐点非法 → 退化为单段线性 */
    if (g <= 0.0f) g = 0.01f;
    if (g >= 1.0f) g = 0.99f;
    if (t <= k) return t * (g / k);
    return g + (t - k) * ((1.0f - g) / (1.0f - k));
}

int16_t js_trigger_out(float mv, const JsCalib *c, const JsConfig *cfg) {
    /* v0.9.11 修：跨度必须按"电压相对中位的物理方向"选，不能按翻转后的符号选。
     * 两侧行程本来就不对称（实测 center 1666 → 下 20 用掉 1646 mV，上 3135 只有 1469 mV），
     * 翻转符号后若仍拿 pos 跨度去归一化"往下推"的那一侧，会把 1469 当满行程，
     * 推到底时 t 冲过 1 被截断 —— 表现是提前饱和、后段没有分辨率，
     * 反方向又永远到不了满偏。 */
    float raw  = mv - c->trig_center_mv;
    float span = (raw < 0.0f) ? c->trig_span_neg_mv : c->trig_span_pos_mv;
    float d    = cfg->trig_invert ? -raw : raw;
    int neg = (d < 0.0f);
    if (neg) d = -d;
    if (d < cfg->trig_dead_mv) return 0;
    if (span < 1.0f) span = 1.0f;                 /* 防除零 */

    /* 死区先扣掉，分母也必须把死区扣掉。
     * 原实现 t = (d - dead) / span：满偏时 t = (span-25)/span = 0.983，
     * 永远到不了 ±1000，等于白白损失 1.7% 行程；分母同步扣死区后满偏精确到 1000。
     * 默认走线性：M10 要求扳机全行程线性度 ≤3%，叠两段折线会把这条指标做坏。
     * 曲线只对摇杆用（摇杆没有线性度指标，细调/快调更有价值）。 */
    float span_eff = span - cfg->trig_dead_mv;
    if (span_eff < 1.0f) span_eff = 1.0f;
    float t = (d - cfg->trig_dead_mv) / span_eff;
    if (t > 1.0f) t = 1.0f;

    float u = cfg->trig_curve ? curve_apply(t, cfg) : t;
    float v = u * cfg->trig_full;

    int16_t out = (int16_t)(v + 0.5f);
    return neg ? (int16_t)(-out) : out;
}
void js_map(const JsFilter *f, const JsCalib *c, const JsConfig *cfg, JsAxes *out) {
    /* 每只摇杆的两轴必须联合处理：死区是圆的，单轴各判会变成方形死区，
     * 斜向小幅推动时两个轴都越限、输出一个假的斜向小值，方向还会在四角跳变。 */
    js_pair_out(f->x,  f->y,  c->off_x,  c->off_y,  0, cfg, &out->x,  &out->y);
    js_pair_out(f->x2, f->y2, c->off_x2, c->off_y2, 1, cfg, &out->x2, &out->y2);
    out->trig = js_trigger_out(f->trig, c, cfg);

    /* 输出符号翻转放在最后、统一做：死区/跨度/曲线都已在 mV 或幅值域算完，
     * 这里只改方向，不影响任何标定结果。覆盖范围是全部下游
     * （OLED、CSV、UDP 报文、HID 报告）。 */
    if (cfg->axis_inv & 0x01) out->x  = (int16_t)(-out->x);
    if (cfg->axis_inv & 0x02) out->y  = (int16_t)(-out->y);
    if (cfg->axis_inv & 0x04) out->x2 = (int16_t)(-out->x2);
    if (cfg->axis_inv & 0x08) out->y2 = (int16_t)(-out->y2);
}
int8_t js_to_hid(int16_t v, int16_t full) {
    if (full <= 0) return 0;
    float s = (float)v * 127.0f / (float)full;
    if (s >  127.0f) s =  127.0f;
    if (s < -127.0f) s = -127.0f;
    return (int8_t)(s >= 0.0f ? (s + 0.5f) : (s - 0.5f));
}