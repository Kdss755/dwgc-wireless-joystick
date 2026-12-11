# -*- coding: utf-8 -*-
# 分析 v0.9.8 + udp_recv v0.4 这一轮（udp_1m.csv，11 列，末列 t_mono_ms）
import csv, sys, statistics, re

PATH = r"D:\DWGC\_t\udp_1m.csv"
SER = r"D:\DWGC\_t\serial_1m.log"

rows = []
bad = 0
with open(PATH, newline="") as f:
    r = csv.reader(f)
    head = next(r)
    for line in r:
        if len(line) < 11:
            bad += 1
            continue
        try:
            rows.append((float(line[0]), int(line[1]), int(line[2]), int(line[3]), int(line[4]),
                         int(line[5]), int(line[6]), int(line[7]), float(line[8]), int(line[9]), float(line[10])))
        except ValueError:
            bad += 1

n = len(rows)
m0, m1 = rows[0][10], rows[-1][10]
dur = (m1 - m0) / 1000.0
print("=" * 72)
print("文件 udp_1m.csv  有效帧=%d  坏行=%d  列=%s" % (n, bad, ",".join(head)))
print("时长(单调时钟) %.2f s   平均 %.1f fps（理论 100）" % (dur, n / dur))
print("墙钟跨度 %.1f s" % ((rows[-1][0] - rows[0][0]) / 1000.0))

dts = [rows[i + 1][10] - rows[i][10] for i in range(n - 1)]
print("\n[到达间隔] 单调时钟")
edges = [(0, 0.5, "<0.5ms"), (0.5, 1, "0.5-1ms"), (1, 5, "1-5ms"), (5, 9, "5-9ms"), (9, 11, "9-11ms(正常)"),
         (11, 20, "11-20ms"), (20, 50, "20-50ms"), (50, 100, "50-100ms"), (100, 500, "100-500ms"), (500, 1e9, ">500ms")]
for lo, hi, lab in edges:
    c = sum(1 for d in dts if lo <= d < hi)
    print("  %-14s : %6d (%5.1f%%)" % (lab, c, 100.0 * c / len(dts)))
pos = [d for d in dts if d > 0]
print("  正间隔中位 %.1f ms  最大 %.0f ms" % (statistics.median(pos), max(pos)))

# 丢包
gaps = []
for i in range(n - 1):
    g = (rows[i + 1][1] - rows[i][1]) % 65536
    if 1 < g < 32768:
        gaps.append((i, g - 1, dts[i]))
lost = sum(g for _, g, _ in gaps)
lost_zero = sum(g for _, g, d in gaps if d <= 0.5)
lost_flow = lost - lost_zero
print("\n[丢包] 断流段=%d  丢=%d  丢包率=%.2f%%  (lost 列末值 %d)" %
      (len(gaps), lost, 100.0 * lost / max(n + lost, 1), rows[-1][9]))
print("       同毫秒跳变(<=0.5ms) 丢 %d (%.1f%%)   跨时间的真断流丢 %d (%.1f%%)" %
      (lost_zero, 100.0 * lost_zero / max(lost, 1), lost_flow, 100.0 * lost_flow / max(lost, 1)))

print("\n[断流长度分布]")
for lo, hi, lab in [(1, 1, "丢1"), (2, 2, "丢2"), (3, 10, "丢3-10"), (11, 50, "丢11-50"),
                    (51, 200, "丢51-200"), (201, 10000, "丢>200")]:
    c = sum(1 for _, g, _ in gaps if lo <= g <= hi)
    s = sum(g for _, g, _ in gaps if lo <= g <= hi)
    print("  %-10s : %4d 段  合计 %5d 包" % (lab, c, s))
if gaps:
    print("\n  最长 6 段:")
    for i, g, d in sorted(gaps, key=lambda x: -x[1])[:6]:
        print("    t+%7.2f s  丢 %4d 包  断流 %7.1f ms" % ((rows[i][10] - m0) / 1000, g, d))

# 成团
clusters = []
cur = 1
for i in range(1, n):
    if dts[i - 1] <= 1.0:
        cur += 1
    else:
        if cur >= 3: clusters.append(cur)
        cur = 1
if cur >= 3: clusters.append(cur)
print("\n[成团到达] >=3 帧挤在 1ms 内的团块 %d 个，最大 %d 帧" % (len(clusters), max(clusters) if clusters else 0))

# 每 10 秒
print("\n[每 10 秒] 收到 | 丢 | 丢包率")
for w in range(0, int(dur) + 1, 10):
    fr = ls = 0
    for i in range(n - 1):
        t = (rows[i][10] - m0) / 1000.0
        if w <= t < w + 10:
            fr += 1
            g = (rows[i + 1][1] - rows[i][1]) % 65536
            if 1 < g < 32768: ls += g - 1
    if fr or ls:
        print("  %3d s | %5d | %5d | %5.1f%%" % (w, fr, ls, 100.0 * ls / max(fr + ls, 1)))

# 串口
print("\n[串口关键行]")
try:
    txt = open(SER, encoding="utf-8", errors="ignore").read().splitlines()
    hz = [l for l in txt if l.startswith("# hz=")]
    stalls = [(int(m.group(1)), int(m.group(2))) for l in hz for m in [re.search(r"stall=(\d+) stallmax_ms=(\d+)", l)] if m]
    links = [l for l in txt if l.startswith("# link:")]
    d = {}
    for l in hz:
        m = re.search(r"link=(\d) ack=(\d+)", l)
        if m: d.setdefault(m.group(1), 0); d[m.group(1)] += 1
    print("  hz 行 %d 条   link=0 %d 次  link=1 %d 次" % (len(hz), d.get("0", 0), d.get("1", 0)))
    if stalls:
        mx = max(s[1] for s in stalls); tot = stalls[-1][0]
        print("  stall 累计 %d 次  单次最长 %d ms" % (tot, mx))
        bad = [s for s in stalls if s[1] >= 20]
        print("  有 stall>=20ms 的秒数 %d / %d" % (len(bad), len(stalls)))
    print("  link 状态切换行: %d 条" % len(links))
    for l in links[:6]:
        print("    " + l.strip())
except FileNotFoundError:
    print("  串口日志不存在")
