#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶跃响应分析（数字注入版）：读 step_selftest 抓取的 8 列 CSV，
按 xmv(原始码) 的跳变定位阶跃沿，直接在时间域分析 xema_mv 的响应。

用法：python analyze_selftest.py <csv>
"""

import csv, math, statistics, sys

def load(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    seq = [int(r["seq"]) for r in rows]
    raw = [int(r["xmv"]) for r in rows]
    ema = [float(r["xema_mv"]) for r in rows]
    # 抓取可能横跨一次复位：丢掉复位之前的数据，只保留最后一段
    start = 0
    for k in range(1, len(seq)):
        if seq[k] < seq[k - 1]:
            start = k
    return seq[start:], raw[start:], ema[start:]

def analyze(seq, ema, i, tag):
    b = statistics.mean(ema[i - 20:i])
    win_end = min(i + 195, len(ema))          # 取阶跃后 1.5~1.95s，避开下一段
    fin = statistics.mean(ema[i + 150:win_end])
    A = fin - b

    def tt(j):
        return (seq[j] - seq[i]) / 100.0

    t10 = t63 = t90 = None
    first = None
    for j in range(i, min(i + 80, len(ema))):
        r = (ema[j] - b) / A
        if first is None and abs(ema[j] - b) > 2.5:
            first = tt(j)
        if t10 is None and r >= 0.10:
            t10 = tt(j)
        if t63 is None and r >= 0.632:
            t63 = tt(j)
        if t90 is None and r >= 0.90:
            t90 = tt(j)

    xs, ys = [], []
    for j in range(i, min(i + 80, len(ema))):
        r = (ema[j] - b) / A
        if 0.10 <= r <= 0.90:
            xs.append(tt(j))
            ys.append(-math.log(1 - r))
    n = len(xs)
    tau = float("nan")
    r2 = float("nan")
    if n >= 2:
        mx, my = sum(xs) / n, sum(ys) / n
        sxx = sum((x - mx) ** 2 for x in xs)
        sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        syy = sum((y - my) ** 2 for y in ys)
        slope = sxy / sxx                     # 单位: 1/s
        tau = 1.0 / slope                     # tau 用秒表示
        r2 = (sxy * sxy) / (sxx * syy)

    print("")
    print("[%s] 基线 %.1f mV -> 稳态 %.1f mV，幅度 %.1f mV" % (tag, b, fin, A))
    print("  首点偏离 %.0f ms | 到10%% %.0f ms | 到63.2%% %.0f ms | 到90%% %.0f ms"
          % (first * 1000, t10 * 1000, t63 * 1000, t90 * 1000))
    print("  10—90%% 上升时间 = %.0f ms | 拟合 tau = %.2f ms (R2=%.4f, n=%d)"
          % ((t90 - t10) * 1000, tau * 1000, r2, n))
    seg = " ".join("%.0f:%.0f" % (tt(j) * 1000, ema[j]) for j in range(i, min(i + 16, len(ema))))
    print("  逐点(ms:mV): " + seg)
    noise = statistics.pstdev(ema[i + 150:win_end])
    print("  高稳态 700ms 窗口 sigma = %.2f mV" % noise)
    return dict(base=b, fin=fin, A=A, t10=t10, t63=t63, t90=t90, tau=tau, r2=r2, noise=noise)

def main():
    path = sys.argv[1]
    seq, raw, ema = load(path)
    steps = [(seq[k - 1], seq[k]) for k in range(1, len(seq)) if seq[k] - seq[k - 1] != 1]
    print("行数 %d，seq 跨度 %d，非连续点 %d 个 %s" % (len(seq), seq[-1] - seq[0], len(steps), steps[:12]))
    up = [k for k in range(1, len(raw)) if raw[k - 1] < 2200 and raw[k] > 3000]
    dn = [k for k in range(1, len(raw)) if raw[k - 1] > 3000 and raw[k] < 2200]
    print("上升沿 idx=%s，下降沿 idx=%s" % (up, dn))
    res = []
    if up:
        res.append(analyze(seq, ema, up[0], "上升 1650->2650mV"))
    if dn:
        res.append(analyze(seq, ema, dn[0], "下降 2650->1650mV"))
    print("")
    print("理论值 alpha=0.35, Ts=10ms: tau = -Ts/ln(1-alpha) = %.1f ms，10—90%% ≈ 2.2tau = %.0f ms"
          % (-10 / math.log(0.65), -10 / math.log(0.65) * 2.2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
