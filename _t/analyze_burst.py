# -*- coding: utf-8 -*-
# 第二层：团块结构 + 时钟跳变现场
import csv, statistics

PATH = r"D:\DWGC\_t\udp_log.csv"
rows = []
with open(PATH, newline="") as f:
    r = csv.reader(f); next(r)
    for line in r:
        if len(line) < 10: continue
        rows.append((float(line[0]), int(line[1]), int(line[2]), int(line[3]), int(line[4]),
                     int(line[5]), int(line[6]), int(line[7]), float(line[8]), int(line[9])))

n = len(rows); t0 = rows[0][0]
dts = [rows[i + 1][0] - rows[i][0] for i in range(n - 1)]

# ---- 团块切分：dt > 5ms 视为块边界 ----
BURST_GAP = 5.0
bursts = []   # (start_idx, end_idx, size, gap_before_ms)
start = 0
prev_end_time = rows[0][0]
for i in range(n - 1):
    if dts[i] > BURST_GAP:
        bursts.append((start, i, i - start + 1, rows[start][0] - prev_end_time))
        prev_end_time = rows[i][0]
        start = i + 1
bursts.append((start, n - 1, n - start, rows[start][0] - prev_end_time))

sizes = [b[2] for b in bursts]
gaps_before = [b[3] for b in bursts[1:]]
print("=" * 70)
print("团块（间隔>5ms 切开）：共 %d 块；平均 %.1f 帧/块；中位 %d 帧；最大 %d 帧" %
      (len(bursts), statistics.mean(sizes), statistics.median(sizes), max(sizes)))
print("块与块之间的时间间隔：中位 %.0f ms  平均 %.0f ms  最大 %.0f ms" %
      (statistics.median(gaps_before), statistics.mean(gaps_before), max(gaps_before)))

# 块间隔直方图（按 ms 分桶）
print("\n[块间间隔分布]")
for lo, hi in [(0, 5), (5, 10), (10, 20), (20, 50), (50, 100), (100, 200), (200, 500), (500, 2000), (2000, 10**9)]:
    c = sum(1 for g in gaps_before if lo <= g < hi)
    print("  %5d-%5d ms : %5d 次 (%.1f%%)" % (lo, hi if hi < 10**8 else 99999, c, 100.0 * c / len(gaps_before)))

# ---- 每块：实际收到 vs 按 100Hz 应产生 ----
print("\n[块内实收 vs 按 100Hz 应产生]  只统计间隔>200ms 的块（避免噪声）")
ratios = []
for (s, e, sz, gap) in bursts[1:]:
    if gap <= 200: continue
    expect = gap * 0.1          # 100 帧/秒
    ratios.append((sz / expect if expect else 0, s, sz, gap, expect))
ratios.sort()
print("  样本数 = %d" % len(ratios))
print("  实际/应有 的比例：最小 %.2f  中位 %.2f  最大 %.2f" %
      (ratios[0][0], statistics.median([x[0] for x in ratios]), ratios[-1][0]))
print("  比例 <0.5 的块数（说明那一大段里丢了一半以上）: %d" % sum(1 for x in ratios if x[0] < 0.5))
print("\n  比值最接近 1 的 5 个块（纯积压后补发，几乎没丢）:")
for r_, s, sz, gap, ex in ratios[-5:]:
    print("    t+%7.2f s  间隔 %6.0f ms  实收 %3d 应有 %5.1f  比值 %.2f" % ((rows[s][0] - t0) / 1000, gap, sz, ex, r_))
print("\n  比值最低的 8 个块（丢得最狠）:")
for r_, s, sz, gap, ex in ratios[:8]:
    print("    t+%7.2f s  间隔 %6.0f ms  实收 %3d 应有 %5.1f  比值 %.2f" % ((rows[s][0] - t0) / 1000, gap, sz, ex, r_))

# ---- 6 次时钟跳变现场 ----
print("\n" + "=" * 70)
print("[墙钟跳变现场] 逐帧前后")
jumps = [(i, dts[i]) for i in range(n - 1) if dts[i] > 2000]
for i, d in jumps:
    print("\n  --- 跳变 %.0f ms，发生在第 %d 帧（seq %d -> %d，lost列 %d -> %d）" %
          (d, i, rows[i][1], rows[i + 1][1], rows[i][9], rows[i + 1][9]))
    for k in range(max(0, i - 3), min(n, i + 4)):
        print("      #%6d  t+%9.3f s  seq=%5d  x=%d y=%d trig=%d vbat=%.1f lost=%d  dt=%s" %
              (k, (rows[k][0] - t0) / 1000, rows[k][1], rows[k][2], rows[k][3], rows[k][6], rows[k][8], rows[k][9],
               ("%.1f" % dts[k - 1]) if k > 0 else "-"))

# ---- 一个典型丢包段的前后细节 ----
print("\n" + "=" * 70)
print("[典型断流细节] 取 100-120 s 之间最长的 3 段")
segs = []
for i in range(n - 1):
    g = (rows[i + 1][1] - rows[i][1]) % 65536
    if g > 1:
        segs.append((i, g - 1, dts[i]))
seg_in = [s for s in segs if 100 <= (rows[s[0]][0] - t0) / 1000 <= 120]
for i, lost, dt in sorted(seg_in, key=lambda x: -x[1])[:3]:
    print("\n  --- t+%.2f s 丢 %d 包，断流时长 %.1f ms" % ((rows[i][0] - t0) / 1000, lost, dt))
    for k in range(max(0, i - 2), min(n, i + 4)):
        print("      #%6d  t+%9.3f s  seq=%5d  dt=%s  lost=%d" %
              (k, (rows[k][0] - t0) / 1000, rows[k][1], ("%.1f" % dts[k - 1]) if k > 0 else "-", rows[k][9]))
