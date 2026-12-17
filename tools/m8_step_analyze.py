"""M8 step response analysis (step CSV).

v0.9.49 起滤波 = 3 点滑动平均 + 一阶低通（tau=3.3 ms, alpha≈0.7802）。
组合滤波器含 2 拍纯延迟，直接对 5%-95% 段做单指数拟合得到的“表观 tau”会偏小且
不具物理意义，判定以设计群延迟 Gd=Gd_MA+Gd_EMA≈6.41 ms 和实测首拍到 90% 的拍数为准。
"""
import math, sys

P = sys.argv[1] if len(sys.argv) > 1 else r"D:\DWGC\_t\w0_m8_step.csv"
TOTAL_MS = 10000.0
TAU_MS = 3.3
MA_WIN = 3
SAMPLE_HZ = 200.0

rows = []
with open(P, encoding="utf-8") as f:
    next(f)
    for line in f:
        p = line.strip().split(",")
        if len(p) == 3:
            el = float(p[0]) / 1000.0
            if el > TOTAL_MS * 1.1:      # drop the wrap row caused by the start race
                continue
            rows.append((el, float(p[1]), float(p[2])))

rows.sort()
print("samples =", len(rows))
span = rows[-1][0] - rows[0][0]
print("span = %.1f ms, mean interval = %.3f ms" % (span, span / (len(rows) - 1)))

lo = min(r[1] for r in rows)
hi = max(r[1] for r in rows)
amp = hi - lo
mid = (lo + hi) / 2
print("raw lo=%.0f hi=%.0f amplitude=%.0f mV" % (lo, hi, amp))

up_i = next(i for i, r in enumerate(rows) if r[1] > mid)
t_up = rows[up_i][0]
print("rise at el = %.2f ms (idx %d)" % (t_up, up_i))

seg = [(r[0] - t_up, (r[2] - lo) / amp) for r in rows[up_i:]]
seg = [(dt, fv) for dt, fv in seg if 0 <= dt <= 200]
print("settled (>=100 ms): %.4f" % (seg[-1][1]))

pts = [(dt, math.log(1 - fv)) for dt, fv in seg if 0.05 < fv < 0.95]
n = len(pts)
sx = sum(p[0] for p in pts); sy = sum(p[1] for p in pts)
sxx = sum(p[0] * p[0] for p in pts); sxy = sum(p[0] * p[1] for p in pts)
slope = (n * sxy - sx * sy) / (n * sxx - sx * sx)
tau = -1.0 / slope
print("fit: tau = %.2f ms (n=%d)" % (tau, n))

print("first 6 samples after step:")
for dt, fv in seg[:6]:
    print("   dt=%5.1f ms  f=%.4f  (%.0f mV)" % (dt, fv, lo + fv * amp))

def cross(level):
    for i in range(1, len(seg)):
        if seg[i - 1][1] < level <= seg[i][1]:
            f0, f1 = seg[i - 1][1], seg[i][1]
            d0, d1 = seg[i - 1][0], seg[i][0]
            k = (level - f0) / (f1 - f0) if f1 != f0 else 0
            return d0 + k * (d1 - d0)
    return float("nan")

for lv in (0.632, 0.9, 0.95):
    print("  t(%.1f%%) = %.2f ms" % (lv * 100, cross(lv)))

Ts = 1000.0 / SAMPLE_HZ
alpha = 1 - math.exp(-Ts / TAU_MS)
gd_ema = (1 - alpha) / alpha * Ts
gd_ma = (MA_WIN - 1) / 2.0 * Ts
print("design: MA=%d + EMA  alpha=%.4f tau=%.2f Gd_MA=%.2f Gd_EMA=%.2f Gd_total=%.2f ms" % (
    MA_WIN, alpha, Ts / -math.log(1 - alpha), gd_ma, gd_ema, gd_ma + gd_ema))

down_i = next(i for i, r in enumerate(rows) if r[1] < mid and i > up_i + 10)
t_dn = rows[down_i][0]
segd = [(r[0] - t_dn, (lo + amp - r[2]) / amp) for r in rows[down_i:]]
segd = [(dt, fv) for dt, fv in segd if 0 <= dt <= 200]
ptsd = [(dt, math.log(1 - fv)) for dt, fv in segd if 0.05 < fv < 0.95]
nd = len(ptsd)
sxd = sum(p[0] for p in ptsd); syd = sum(p[1] for p in ptsd)
sxxd = sum(p[0] * p[0] for p in ptsd); sxyd = sum(p[0] * p[1] for p in ptsd)
sl = (nd * sxyd - sxd * syd) / (nd * sxxd - sxd * sxd)
print("fall edge: tau = %.2f ms (n=%d)" % (-1.0 / sl, nd))
