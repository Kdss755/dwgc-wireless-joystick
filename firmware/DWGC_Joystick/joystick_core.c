/* ============================================================
 * joystick_core.c —— 与平台无关的摇杆处理核心（纯 C，无 Arduino 依赖）
 * 见 joystick_core.h 的设计说明。
 * ============================================================ */
#include "joystick_core.h"
#include <math.h>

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
void js_filter_reset(JsFilter *f, const float raw[6]) {
    f->x    = raw[0];
    f->y    = raw[1];
    f->x2   = raw[2];
    f->y2   = raw[3];
    f->trig = raw[4];
    f->vbat = raw[5];
}

void js_filter_update(JsFilter *f, const float raw[6], float alpha) {
    f->x    = alpha * raw[0] + (1.0f - alpha) * f->x;
    f->y    = alpha * raw[1] + (1.0f - alpha) * f->y;
    f->x2   = alpha * raw[2] + (1.0f - alpha) * f->x2;
    f->y2   = alpha * raw[3] + (1.0f - alpha) * f->y2;
    f->trig = alpha * raw[4] + (1.0f - alpha) * f->trig;
    f->vbat = alpha * raw[5] + (1.0f - alpha) * f->vbat;
}

int16_t js_axis_out(float mv, float center_mv, float dead_mv,
                    float adc_max_mv, int16_t full) {
    float d = mv - center_mv;
    if (fabsf(d) < dead_mv) return 0;

    /* 两个方向的可用行程不同：向上只剩 adc_max - center，向下只有 center */
    float span = (d > 0.0f) ? (adc_max_mv - center_mv) : center_mv;
    if (span < 1.0f) return 0;                    /* 防除零：中位填错时的兜底 */

    float v = (d / span) * (float)full;
    if (v >  (float)full) v =  (float)full;
    if (v < -(float)full) v = -(float)full;
    return (int16_t)(v >= 0.0f ? (v + 0.5f) : (v - 0.5f));
}
/*今天读到这里*/
int16_t js_trigger_out(float mv, const JsCalib *c, const JsConfig *cfg) {
    float d = cfg->trig_invert ? (c->trig_center_mv - mv) : (mv - c->trig_center_mv);
    int neg = (d < 0.0f);
    float span = neg ? c->trig_span_neg_mv : c->trig_span_pos_mv;
    if (neg) d = -d;
    if (d < cfg->trig_dead_mv) return 0;
    if (span < 1.0f) span = 1.0f;                 /* 防除零 */

    float v = (d / span) * cfg->trig_full;
    if (v > cfg->trig_full) v = cfg->trig_full;

    int16_t out = (int16_t)(v + 0.5f);
    return neg ? (int16_t)(-out) : out;
}
void js_map(const JsFilter *f, const JsCalib *c, const JsConfig *cfg, JsAxes *out) {
    out->x    = js_axis_out(f->x,    c->off_x,  cfg->joy_deadzone_mv, cfg->adc_max_mv, JS_AXIS_FULL);
    out->y    = js_axis_out(f->y,    c->off_y,  cfg->joy_deadzone_mv, cfg->adc_max_mv, JS_AXIS_FULL);
    out->x2   = js_axis_out(f->x2,   c->off_x2, cfg->joy_deadzone_mv, cfg->adc_max_mv, JS_AXIS_FULL);
    out->y2   = js_axis_out(f->y2,   c->off_y2, cfg->joy_deadzone_mv, cfg->adc_max_mv, JS_AXIS_FULL);
    out->trig = js_trigger_out(f->trig, c, cfg);
}
int8_t js_to_hid(int16_t v, int16_t full) {
    if (full <= 0) return 0;
    float s = (float)v * 127.0f / (float)full;
    if (s >  127.0f) s =  127.0f;
    if (s < -127.0f) s = -127.0f;
    return (int8_t)(s >= 0.0f ? (s + 0.5f) : (s - 0.5f));
}