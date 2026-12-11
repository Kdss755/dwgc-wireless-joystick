# -*- coding: utf-8 -*-
# 分析第一次完整 UDP 测试数据 udp_log.csv
import csv, sys, statistics

PATH = r"D:\DWGC\_t\udp_log.csv"

rows = []
bad_lines = 0
with open(PATH, newline="") as f:
    r = csv.reader(f)
    header = next(r)
    for line in r:
        if len(line) < 10:
            bad_lines += 1
            continue
        try:
            rows.append((float(line[0]), int(line[1]), int(line[2]), int(line[3]),
                         int(line[4]), int(line[5]), int(line[6]), int(line[7]),
                         float(line[8]), int(line[9])))
        except ValueError:
            bad_lines += 1

n = len(rows)
t0, t1 = rows[0][0], rows[-1][0]
dur = (t1 - t0) / 1000.0
print("=" * 60)
print("文件: udp_log.csv   有效帧=%d   坏行=%d" % (n, bad_lines))
print("表头: %s" % ",".join(header))
print("时长 %.2f s  平均 %.1f fps  (理论 100 fps)" % (dur, n / dur if dur else 0))

# ---- 时间轴 ----
dts = [rows[i + 1][0] - rows[i][0] for i in range(n - 1)]
neg = [d for d in dts if d < 0]
big_step = [(i, d) for i, d in enumerate(dts) if d > 2000]
print("\n[时间轴] dt<0 的次数=%d   跨度>2s 的墙钟跳变=%d 次" % (len(neg), len(big_step)))
if neg:
    print("  负跳变样本:", neg[:5], " 总负跳变和 %.0f ms" % sum(neg))
if big_step:
    for i, d in big_step[:8]:
        print("  第 %d 帧后墙钟跳 %.0f ms (seq %d->%d)" % (i, d, rows[i][1], rows[i + 1][1]))

# ---- 序号连续性 / 丢包 ----
gaps = []
dup = 0
reset_like = 0
for i in range(n - 1):
    g = (rows[i + 1][1] - rows[i][1]) % 65536
    if g == 0:
        dup += 1
    elif g >= 32768:
        reset_like += 1
        gaps.append((i, g, rows[i][1], rows[i + 1][1]))
    elif g > 1:
        gaps.append((i, g, rows[i][1], rows[i + 1][1]))

lost_total = sum(g - 1 for _, g, _, _ in gaps)
print("\n[序号] 重复seq=%d   疑似回绕/重启跳变=%d" % (dup, reset_like))
print("[丢包] 断流段数=%d   按 seq 推算丢失=%d   丢包率=%.2f%%" % (len(gaps), lost_total, 100.0 * lost_total / (n + lost_total)))
print("       CSV 末行 lost 列 = %d   （应与推算一致）" % rows[-1][9])

buckets = [(2, 2), (3, 10), (11, 50), (51, 200), (201, 500), (501, 10 ** 9)]
print("\n[断流长度分布]（单位：连续丢失的包数）")
for lo, hi in buckets:
    c = sum(1 for _, g, _, _ in gaps if lo <= g - 1 <= hi)
    seg = sum(g - 1 for _, g, _, _ in gaps if lo <= g - 1 <= hi)
    lab = "%d" % lo if lo == hi else ("%d-%d" % (lo, hi) if hi < 10 ** 8 else ">%d" % lo)
    print("  丢 %-9s : %4d 段   合计 %6d 包" % (lab, c, seg))

print("\n[最长的 10 次断流]")
for i, g, a, b in sorted(gaps, key=lambda x: -x[1])[:10]:
    print("  t+%8.2f s  丢 %4d 包  持续约 %6.1f ms   seq %d -> %d" %
          ((rows[i][0] - t0) / 1000.0, g - 1, dts[i] if i < len(dts) else 0, a, b))

# ---- 到达间隔分布 ----
print("\n[到达间隔分布]（相邻两帧接收时间差）")
edges = [0, 0.5, 1, 5, 10, 15, 20, 50, 100, 500, 10 ** 9]
labels = ["<0.5ms", "0.5-1ms", "1-5ms", "5-10ms", "10-15ms", "15-20ms", "20-50ms", "50-100ms", "100-500ms", ">500ms"]
for k, lab in enumerate(labels):
    c = sum(1 for d in dts if edges[k] <= d < edges[k + 1])
    print("  %-10s : %6d  (%5.1f%%)" % (lab, c, 100.0 * c / len(dts)))
pos = [d for d in dts if d > 0]
print("  正间隔中位数 %.1f ms   平均 %.1f ms   最大 %.0f ms" %
      (statistics.median(pos), sum(pos) / len(pos), max(pos)))

# ---- “成团到达”检测：连续多帧堆在同一毫秒 ----
clusters = []
cur = 1
for i in range(1, n):
    if dts[i - 1] <= 1.0:
        cur += 1
    else:
        if cur >= 3:
            clusters.append((i - cur, cur))
        cur = 1
if cur >= 3:
    clusters.append((n - cur, cur))
print("\n[成团到达] 连续 <=1ms 到达的团块（>=3 帧）共 %d 个；最大一团 %d 帧" %
      (len(clusters), max([c for _, c in clusters]) if clusters else 0))
for idx, cnt in sorted(clusters, key=lambda x: -x[1])[:6]:
    print("  t+%8.2f s 起 %3d 帧堆在一起" % ((rows[idx][0] - t0) / 1000.0, cnt))

# ---- 每个断流段：断流结束后是不是“一阵猛灌” ----
after_gap_fast = 0
for i, g, _, _ in gaps:
    if i + 3 < n:
        d1 = rows[i + 1][0] - rows[i][0]
        d2 = rows[i + 2][0] - rows[i + 1][0]
        if d1 <= 5 and d2 <= 5:
            after_gap_fast += 1
print("\n[断流后首两帧间隔 <=5ms 的段数] %d / %d  (%.0f%%)  —— 高说明是'积压后一次性下发/一次性收包'" %
      (after_gap_fast, len(gaps), 100.0 * after_gap_fast / max(1, len(gaps))))

# ---- 每秒丢包时间序列 ----
sec = {}
for i in range(n - 1):
    s = int((rows[i][0] - t0) // 1000)
    sec.setdefault(s, [0, 0])
    sec[s][0] += 1
    g = (rows[i + 1][1] - rows[i][1]) % 65536
    if g > 1 and g < 32768:
        sec[s][1] += g - 1
S = [sec.get(k, [0, 0]) for k in range(int(dur) + 1)]
loss_series = [100.0 * v[1] / max(1, v[0] + v[1]) for v in S]
print("\n[每秒丢包率] 前 60 秒逐秒：")
print("  " + " ".join("%4.0f" % x for x in loss_series[:60]))
worst = sorted(range(len(loss_series)), key=lambda k: -loss_series[k])[:10]
print("  最差 10 秒: " + ", ".join("%ds=%.0f%%" % (k, loss_series[k]) for k in worst))
zero_sec = sum(1 for x in loss_series[:int(dur)] if x == 0)
print("  零丢包秒数 = %d / %d (%.0f%%)" % (zero_sec, int(dur), 100.0 * zero_sec / int(dur)))

# 自相关（查周期性）
def autocorr(series, lag):
    m = sum(series) / len(series)
    num = sum((series[i] - m) * (series[i + lag] - m) for i in range(len(series) - lag))
    den = sum((x - m) ** 2 for x in series)
    return num / den if den else 0
ac = [(lag, autocorr(loss_series[:-1], lag)) for lag in range(1, 121)]
top = sorted(ac, key=lambda x: -abs(x[1]))[:5]
print("  自相关最强的前 5 个滞后: " + ", ".join("%ds r=%.2f" % (l, r) for l, r in top))

# ---- 输入数据健全性 ----
xs = [r[2] for r in rows]; ys = [r[3] for r in rows]; x2 = [r[4] for r in rows]; y2 = [r[5] for r in rows]
tr = [r[6] for r in rows]; bt = set(r[7] for r in rows); vb = [r[8] for r in rows]
print("\n[输入数据]")
print("  x  %d..%d   y  %d..%d   x2 %d..%d   y2 %d..%d   trig %d..%d" %
      (min(xs), max(xs), min(ys), max(ys), min(x2), max(x2), min(y2), max(y2), min(tr), max(tr)))
print("  buttons 出现过的值: %s" % sorted(bt))
print("  vbat %.2f..%.2f V" % (min(vb), max(vb)))
mv = sum(1 for r in rows if r[2] or r[3] or r[4] or r[5] or r[6] or r[7])
print("  非零输入帧 = %d (%.1f%%)  —— 0 说明整轮是静止裸测" % (mv, 100.0 * mv / n))

# ---- 与丢包重叠：丢包时用户是否在动 ----
print("\n[丢包段内的输入状态]")
moving = sum(1 for i, g, _, _ in gaps if any(rows[i][k] for k in (2, 3, 4, 5, 6, 7)))
print("  断流段起始帧带非零输入的段数 = %d / %d" % (moving, len(gaps)))

# ---- 输出逐 10 秒汇总 ----
print("\n[每 10 秒汇总]  t(s) | 收到帧 | 丢包 | 丢包率 | 平均fps")
for w in range(0, int(dur) + 1, 10):
    fr = sum(v[0] for v in S[w:w + 10])
    ls = sum(v[1] for v in S[w:w + 10])
    print("  %5d | %6d | %5d | %5.1f%% | %5.1f" % (w, fr, ls, 100.0 * ls / max(1, fr + ls), fr / 10.0))
