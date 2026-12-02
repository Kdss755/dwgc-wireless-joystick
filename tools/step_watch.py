#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DWGC 阶跃自触发抓取：后台常驻，等你自己遮挡，凑够沿数就收工落盘。

用法（后台运行，用户随后手动遮挡/松开）：
    python step_watch.py --port COM5 --max-seconds 120 --edges 6 --out step.csv
"""

import argparse, csv, sys, time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM5")
    ap.add_argument("--max-seconds", type=float, default=120)
    ap.add_argument("--edges", type=int, default=6)
    ap.add_argument("--thresh", type=int, default=600)
    ap.add_argument("--out", default=r"D:\DWGC\_prestudy\step.csv")
    ap.add_argument("--tail", type=float, default=3.0)
    args = ap.parse_args()

    import serial
    ser = serial.Serial(args.port, 115200, timeout=0.2)
    rows, prev, edges = [], None, 0
    last_edge = 0.0
    t0 = time.time()

    try:
        while time.time() - t0 < args.max_seconds:
            line = ser.readline().decode("ascii", "ignore").strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(",")
            if len(parts) != 8:
                continue
            try:
                v = [int(p) for p in parts]
            except ValueError:
                continue
            rows.append(v)
            if prev is not None and abs(v[4] - prev) > args.thresh:
                edges += 1
                last_edge = time.time()
            prev = v[4]
            if edges >= args.edges and (time.time() - last_edge) > args.tail:
                break
    finally:
        ser.close()

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["seq", "x", "y", "trig", "xmv", "ymv", "tmv", "xema_mv"])
        w.writerows(rows)

    print(f"rows={len(rows)} edges={edges} t={time.time()-t0:.1f}s out={args.out}")


if __name__ == "__main__":
    sys.exit(main())
