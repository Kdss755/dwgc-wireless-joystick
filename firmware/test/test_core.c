/* ============================================================
 * test_core.c —— joystick_core 的 PC 端单元测试（纯 C，无 Arduino 依赖）
 *
 * 用途：把台账里「理论值」那几项（M5/M6/M8/M9/M10）从"靠人算"变成可一键复跑。
 * 不改任何产品代码；只调用 firmware/DWGC_Joystick/joystick_core.c 的公开接口。
 *
 * 运行：powershell -NoProfile -ExecutionPolicy Bypass -File tools\run_core_tests.ps1
 * 或直接：gcc -std=c99 -O2 -Wall -Wextra -Ifirmware/DWGC_Joystick test_core.c joystick_core.c -lm
 * ============================================================ */
#include <stdio.h>
#include <math.h>
#include "joystick_core.h"

static int g_pass = 0;
static int g_fail = 0;

static void check_near(const char *name, double got, double want, double tol) {
    if (fabs(got - want) <= tol) {
        g_pass++;
        printf("  PASS  %-46s got=%.4f want=%.4f (+-%.4f)\n", name, got, want, tol);
    } else {
        g_fail++;
        printf("  FAIL  %-46s got=%.4f want=%.4f (+-%.4f)\n", name, got, want, tol);
    }
}

static void check_int(const char *name, long got, long want) {
    if (got == want) {
        g_pass++;
        printf("  PASS  %-46s got=%ld want=%ld\n", name, got, want);
    } else {
        g_fail++;
        printf("  FAIL  %-46s got=%ld want=%ld\n", name, got, want);
    }
}

/* 与 config.h 的出厂默认值同口径（不 include config.h：那是固件头，带 Arduino 宏） */
static void make_defaults(JsConfig *cfg) {
    cfg->adc_min_mv      = 0.0f;
    cfg->adc_max_mv      = 3100.0f;
    cfg->center_ref_mv   = 1650.0f;
    cfg->joy_deadzone_mv = 75.0f;
    cfg->curve_knee_norm = 0.30f;
    cfg->curve_low_gain  = 0.15f;
    cfg->trig_dead_mv    = 70.0f;
    cfg->trig_full       = 1000.0f;
    cfg->trig_curve      = 0;
    cfg->trig_invert     = 0;
    cfg->axis_inv        = 0x05;            /* config.h JS_AXIS_INV_MASK：只翻两只摇杆的 X */
    for (int i = 0; i < 4; i++) {
        cfg->ax_min_mv[i] = 0.0f;           /* 未标定 → 退回 adc_min/adc_max */
        cfg->ax_max_mv[i] = 0.0f;
    }
}

int main(void) {
    JsConfig cfg;
    make_defaults(&cfg);

    /* ---------- M8：滤波系数与群延迟 ---------- */
    printf("== M8 滤波（3 点滑动平均 + 一阶低通） ==\n");
    {
        float alpha = js_alpha_from_tau(3.3f, 200.0f);
        check_near("js_alpha_from_tau(3.3 ms, 200 Hz)", alpha, 0.7802, 5e-4);

        float gd_ma  = js_ma_group_delay_ms(200.0f);
        float gd_ema = js_group_delay_ms(alpha, 200.0f);
        check_near("js_ma_group_delay_ms(200 Hz) = 5 ms", gd_ma, 5.0, 1e-4);
        check_near("js_group_delay_ms(alpha, 200 Hz)", gd_ema, 1.41, 0.02);
        check_near("组合群延迟 Gd_MA + Gd_EMA <= 7 ms", gd_ma + gd_ema, 6.41, 0.03);

        /* 滤波后静止输入不应漂移：reset 后喂常数应保持常数 */
        JsFilter f;
        float raw[6] = { 1700.0f, 1600.0f, 1800.0f, 1500.0f, 1666.0f, 3150.0f };
        js_filter_reset(&f, raw);
        for (int i = 0; i < 20; i++) js_filter_update(&f, raw, alpha);
        check_near("恒定输入滤波后 x 不漂移", f.x, 1700.0, 1e-3);
    }

    /* ---------- M6：圆形死区边界 ---------- */
    printf("== M6 圆形死区（dz = 75 mV，中位 1650 mV） ==\n");
    {
        int16_t ox, oy;
        js_pair_out(1650.0f + 74.0f, 1650.0f, 1650.0f, 1650.0f, 0, &cfg, &ox, &oy);
        check_int("半径 74 mV（< dz）→ x 输出 0", ox, 0);
        check_int("半径 74 mV（< dz）→ y 输出 0", oy, 0);

        js_pair_out(1650.0f + 76.0f, 1650.0f, 1650.0f, 1650.0f, 0, &cfg, &ox, &oy);
        if (ox > 0 && oy == 0) {
            g_pass++; printf("  PASS  %-46s got=(%d, %d) 方向不变\n", "半径 76 mV（> dz）→ x>0, y=0", ox, oy);
        } else {
            g_fail++; printf("  FAIL  %-46s got=(%d, %d) want x>0, y=0\n", "半径 76 mV（> dz）→ x>0, y=0", ox, oy);
        }

        /* 斜向：半径落在圆内必须两轴都为 0（方形死区才会漏出斜向小值） */
        js_pair_out(1650.0f + 52.0f, 1650.0f + 52.0f, 1650.0f, 1650.0f, 0, &cfg, &ox, &oy);
        check_int("斜向 r=73.5 mV（< dz）→ x=0", ox, 0);
        check_int("斜向 r=73.5 mV（< dz）→ y=0", oy, 0);

        js_pair_out(1650.0f + 54.0f, 1650.0f + 54.0f, 1650.0f, 1650.0f, 0, &cfg, &ox, &oy);
        check_int("斜向 r=76.4 mV（> dz）→ x == y（45° 不偏转）", (long)(ox - oy), 0);
    }

    /* ---------- M9：两段折线 ---------- */
    printf("== M9 两段折线（knee=0.30, low_gain=0.15, 满量程 ±2000） ==\n");
    {
        /* 沿 +X 方向：r_max = 3100 - 1650 = 1450，t = (r - 75) / (1450 - 75) */
        int16_t ox, oy;
        const float r_max = 1450.0f;
        const float dz = 75.0f;

        float r_knee = dz + 0.30f * (r_max - dz);   /* t = knee → 输出 = low_gain * 2000 = 300 */
        js_pair_out(1650.0f + r_knee, 1650.0f, 1650.0f, 1650.0f, 0, &cfg, &ox, &oy);
        check_near("t = knee 处输出 = low_gain × 2000", (double)ox, 300.0, 1.5);

        float r_mid = dz + 0.80f * (r_max - dz);    /* t = 0.8 → 0.15 + 0.5×(0.85/0.70) = 0.75714 → 1514.3 */
        js_pair_out(1650.0f + r_mid, 1650.0f, 1650.0f, 1650.0f, 0, &cfg, &ox, &oy);
        check_near("t = 0.80 处输出 = 1514", (double)ox, 0.15 * 2000.0 + 0.5 * (0.85 / 0.70) * 2000.0, 1.5);

        js_pair_out(3100.0f, 1650.0f, 1650.0f, 1650.0f, 0, &cfg, &ox, &oy);
        check_int("t = 1（推到实测边界）→ 满偏 2000", ox, 2000);
    }

    /* ---------- M10 / 扳机：双侧跨度扣死区后精确满偏 ±1000 ---------- */
    printf("== 扳机（center=1666, pos=1469, neg=1646, dead=70，线性） ==\n");
    {
        JsCalib cal = { 0 };
        cal.trig_center_mv    = 1666.0f;
        cal.trig_span_pos_mv  = 1469.0f;
        cal.trig_span_neg_mv  = 1646.0f;

        check_int("正侧满偏（1666+1469=3135 mV）→ +1000", js_trigger_out(3135.0f, &cal, &cfg), 1000);
        check_int("负侧满偏（1666-1646=20 mV）→ -1000",  js_trigger_out(20.0f,   &cal, &cfg), -1000);
        check_int("正侧死区内（+69 mV）→ 0",             js_trigger_out(1666.0f + 69.0f, &cal, &cfg), 0);
        check_int("负侧死区内（-69 mV）→ 0",             js_trigger_out(1666.0f - 69.0f, &cal, &cfg), 0);
        check_int("正侧半程（dead + 0.5×span_eff）→ +500",
                  js_trigger_out(1666.0f + 70.0f + 0.5f * (1469.0f - 70.0f), &cal, &cfg), 500);
        check_int("负侧半程（-(dead + 0.5×span_eff)）→ -500",
                  js_trigger_out(1666.0f - 70.0f - 0.5f * (1646.0f - 70.0f), &cal, &cfg), -500);
    }

    /* ---------- 符号掩码 0x05：只翻 X，不翻 Y / 扳机 ---------- */
    printf("== 符号掩码 axis_inv=0x05（bit0=左X, bit2=右X） ==\n");
    {
        JsFilter f;
        float raw[6] = { 1650.0f + 400.0f, 1650.0f + 400.0f, 1650.0f + 400.0f, 1650.0f + 400.0f, 1666.0f, 3150.0f };
        js_filter_reset(&f, raw);
        JsCalib cal = { 0 };
        cal.off_x = cal.off_y = cal.off_x2 = cal.off_y2 = 1650.0f;
        cal.trig_center_mv = 1666.0f;
        cal.trig_span_pos_mv = 1469.0f;
        cal.trig_span_neg_mv = 1646.0f;

        JsAxes out;
        js_map(&f, &cal, &cfg, &out);
        if (out.x < 0 && out.y > 0 && out.x2 < 0 && out.y2 > 0) {
            g_pass++; printf("  PASS  %-46s got=(%d,%d,%d,%d)\n", "0x05：左X/右X 取反，Y 保持", out.x, out.y, out.x2, out.y2);
        } else {
            g_fail++; printf("  FAIL  %-46s got=(%d,%d,%d,%d) want (-,+, -, +)\n", "0x05：左X/右X 取反，Y 保持", out.x, out.y, out.x2, out.y2);
        }
        check_int("左X 与右X 幅值相等", (long)(out.x - out.x2), 0);
        check_int("扳机中位输出 0", out.trig, 0);

        /* 关闭掩码时 X 为正 → 证明翻转确实来自掩码 */
        JsConfig cfg0 = cfg; cfg0.axis_inv = 0;
        JsAxes out0;
        js_map(&f, &cal, &cfg0, &out0);
        check_int("axis_inv=0 时左X 为正（掩码生效的前提）", (out0.x > 0) ? 1 : 0, 1);

        /* HID 降位：±2000 → ±127 */
        check_int("js_to_hid(+2000, 2000) = +127", js_to_hid(2000, 2000), 127);
        check_int("js_to_hid(-2000, 2000) = -127", js_to_hid(-2000, 2000), -127);
        check_int("js_to_hid(0, 2000) = 0",        js_to_hid(0, 2000), 0);
    }

    printf("\n%d passed, %d failed\n", g_pass, g_fail);
    if (g_fail == 0) {
        printf("CORE_TESTS OK (%d checks)\n", g_pass);
        return 0;
    }
    printf("CORE_TESTS FAIL\n");
    return 1;
}