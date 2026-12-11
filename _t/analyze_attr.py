# -*- coding: utf-8 -*-
# 第三层：把 6828 个丢包按"丢之前隔了多久"归类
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

buckets = [(0, 0.5, "同一时刻(<=0.5ms)"), (0.5, 5, "0.5-5ms"), (5, 20, "5-20ms"),
           (20, 100, "20-100ms"), (100, 500, "100-500ms"), (500, 2000, "0.5-2s"),
           (2000, 1e9, ">2s")]
lost_by = {b[2]: [0, 0] for b in buckets}
gap_count = {b[2]: 0 for b in buckets}
real_gap = []   # (dt, gap) 用于判断“真实断流”与“时钟步进”
for i in range(n - 1):
    g = (rows[i + 1][1] - rows[i][1]) % 65536
    if g <= 1 or g >= 32768:
        continue
    dt = dts[i]
    for lo, hi, lab in buckets:
        if lo <= dt < hi:
            lost_by[lab][0] += 1
            lost_by[lab][1] += g - 1
            gap_count[lab] += 1
            break
    real_gap.append((dt, g - 1))

print("=" * 74)
print("[丢包归因] 按'这一包到达前，上一次收包距今多久'分类")
print("%-20s %8s %10s %10s" % ("断流前静默时长", "段数", "丢包数", "占比"))
for lo, hi, lab in buckets:
    c, s = lost_by[lab]
    print("%-20s %8d %10d %9.1f%%" % (lab, c, s, 100.0 * s / 6828))

zero = lost_by["同一时刻(<=0.5ms)"][1]
print("\n>> 其中 %d 包（%.1f%%）是在'同一毫秒'里 seq 突然跳掉的 —— 时间没走，包却没了" %
      (zero, 100.0 * zero / 6828))

# 真实断流 vs 时钟步进：dt 与 gap 是否成 100Hz 比例
print("\n[墙钟大跳变分类]  gap 应约等于 dt×0.1，若远小于则说明是系统时钟被校时跳了一下")
for i in range(n - 1):
    if dts[i] > 2000:
        g = (rows[i + 1][1] - rows[i][1]) % 65536
        expect = dts[i] * 0.1
        kind = "真实断流" if (g - 1) / expect > 0.5 else "时钟步进(假断流)"
        print("  t+%7.2f s  dt=%7.0f ms  丢=%4d  应有≈%5.1f  比值=%.2f  -> %s" %
              ((rows[i][0] - t0) / 1000, dts[i], g - 1, expect, (g - 1) / expect, kind))

# 反向：真实断流（dt>50ms 且 gap 比例接近）共有多少包
real = sum(g for dt, g in real_gap if dt > 50)
bursty = sum(g for dt, g in real_gap if dt <= 0.5)
print("\n[汇总] 静默>50ms 的真断流里丢 %d 包 (%.1f%%)；同一毫秒内跳掉 %d 包 (%.1f%%)" %
      (real, 100.0 * real / 6828, bursty, 100.0 * bursty / 6828))

# 每秒采样是否也被批量：统计每秒的首帧与末帧
print("\n[吞吐结构] 理论 100 Hz 下，两帧间隔应≈10ms")
same = sum(1 for d in dts if d < 0.5)
print("  间隔<0.5ms 的相邻对: %d (%.1f%%) ，说明主机是'一次收一串'" % (same, 100.0 * same / len(dts)))
n10 = sum(1 for d in dts if 9 <= d <= 11)
print("  间隔在 9-11ms（正常 100Hz 节奏）的相邻对: %d (%.1f%%)" % (n10, 100.0 * n10 / len(dts)))
