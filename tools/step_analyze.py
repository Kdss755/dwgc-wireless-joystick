#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DWGC 预研 · 阶跃响应分析

读 step_capture.py 抓到的 CSV，自动找出原始通道（xmv）的阶跃沿，
然后对滤波后通道（xema）算：延时、10%—90% 上升时间、时间常数 τ、
稳态误差、稳态噪声。输出可直接抄进报告的表格。

用法：
    python step_analyze.py --csv D:\\DWGC\\_prestudy\\step.csv
"""

import argparse
import csv
import math


def load(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        for d in r:
            rows.append({k: float(v) for k, v in d.items()})
    return rows


def find_steps(rows, thresh=300):
    """在 xmv 上找上升/下降沿，返回 [(i_edge, direction)]"""
    steps = []
    prev = rows[0]["xmv"]
    for i in range(1, len(rows)):
        cur = rows[i]["xmv"]
        if cur - prev > thresh:
            steps.append((i, +1))
        elif prev - cur > thresh:
            steps.append((i, -1))
        prev = cur
    return steps


def analyze_segment(rows, i_edge, direction, tail=60):
    """以 i_edge 为沿的位置，取前 10 行做稳态起点，取后 tail 行做稳态终点"""
    pre = rows[max(0, i_edge - 10):i_edge]
    post = rows[i_edge + tail - 20:i_edge + tail] if len(rows) > i_edge + tail else rows[-10:]
    v_start = sum(r["xema_mv"] for r in pre) / max(1, len(pre))
    v_end = sum(r["xema_mv"] for r in post) / max(1, len(post))
    amp = v_end - v_start

    if abs(amp) < 20:
        return None

    # 滤波滞后：从沿开始到 xema 第一次离开起点 1% 幅度
    t_delay = None
    for k in range(len(rows) - i_edge):
        r = rows[i_edge + k]
        if abs(r["xema_mv"] - v_start) > 0.01 * abs(amp):
            t_delay = (r["seq"] - rows[i_edge]["seq"]) / 100.0
            break

    # 10% / 90% 时刻
    t10 = t90 = None
    for k in range(len(rows) - i_edge):
        r = rows[i_edge + k]
        frac = (r["xema_mv"] - v_start) / amp
        if t10 is None and frac >= 0.10:
            t10 = (r["seq"] - rows[i_edge]["seq"]) / 100.0
        if t90 is None and frac >= 0.90:
            t90 = (r["seq"] - rows[i_edge]["seq"]) / 100.0
            break

    rise = None if (t10 is None or t90 is None) else (t90 - t10)

    # τ：对 (0,1) 区间的点做 ln(1-frac) 对 t 的线性拟合，斜率 = -1/τ
    pts = []
    for k in range(len(rows) - i_edge):
        r = rows[i_edge + k]
        frac = (r["xema_mv"] - v_start) / amp
        if 0.05 < frac < 0.95:
            t = (r["seq"] - rows[i_edge]["seq"]) / 100.0
            pts.append((t, math.log(1.0 - frac)))
    tau = None
    if len(pts) >= 3:
        n = len(pts)
        sx = sum(p[0] for p in pts)
        sy = sum(p[1] for p in pts)
        sxx = sum(p[0] * p[0] for p in pts)
        sxy = sum(p[0] * p[1] for p in pts)
        slope = (n * sxy - sx * sy) / (n * sxx - sx * sx)
        if slope < 0:
            tau = -1.0 / slope

    # 稳态噪声（末段 xema 的标准差）
    tail_rows = rows[-50:]
    mean = sum(r["xema_mv"] for r in tail_rows) / len(tail_rows)
    sigma = math.sqrt(sum((r["xema_mv"] - mean) ** 2 for r in tail_rows) / len(tail_rows))

    return {
        "dir": direction,
        "v_start": v_start,
        "v_end": v_end,
        "amp": amp,
        "delay_ms": None if t_delay is None else t_delay * 1000,
        "rise_ms": None if rise is None else rise * 1000,
        "tau_ms": None if tau is None else tau * 1000,
        "sigma_mv": sigma,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="D:\\DWGC\\_prestudy\\step.csv")
    ap.add_argument("--tail", type=int, default=120, help="沿之后取多少行作为稳态")
    args = ap.parse_args()

    rows = load(args.csv)
    if len(rows) < 200:
        print(f"样本太少（{len(rows)} 行），至少抓 5 秒。")
        return 1

    steps = find_steps(rows)
    if not steps:
        print("没检测到阶跃（阈值 300 码）。可能是遮挡/松开幅度太小，或节奏太快。")
        return 1

    print(f"总样本 {len(rows)} 行（{len(rows)/50:.1f}s）  检测到 {len(steps)} 个阶跃沿\n")
    print(f"{'#':>3}  {'方向':<4} {'起点mV':>8} {'终点mV':>8} {'幅度mV':>8} "
          f"{'滞后ms':>8} {'10-90%ms':>9} {'τms':>7}")
    results = []
    for k, (i, d) in enumerate(steps):
        s = analyze_segment(rows, i, d, tail=args.tail)
        if not s:
            continue
        results.append(s)
        arrow = "↑" if d > 0 else "↓"
        print(f"{k+1:>3}  {arrow:<4} {s['v_start']:8.0f} {s['v_end']:8.0f} {s['amp']:8.0f} "
              f"{(s['delay_ms'] if s['delay_ms'] is not None else float('nan')):8.0f} "
              f"{(s['rise_ms'] if s['rise_ms'] is not None else float('nan')):9.0f} "
              f"{(s['tau_ms'] if s['tau_ms'] is not None else float('nan')):7.1f}")

    if results:
        taus = [s["tau_ms"] for s in results if s["tau_ms"]]
        rises = [s["rise_ms"] for s in results if s["rise_ms"]]
        print()
        if taus:
            print(f"平均时间常数 τ = {sum(taus)/len(taus):.1f} ms")
        if rises:
            print(f"平均 10—90% 上升时间 = {sum(rises)/len(rises):.1f} ms")
        print(f"末段稳态噪声 σ ≈ {results[-1]['sigma_mv']:.1f} mV")
        print("\n理论值（α=0.35，Ts=10ms）：τ = -Ts/ln(1-α) = 23.2 ms，10—90% ≈ 2.3τ ≈ 53 ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
