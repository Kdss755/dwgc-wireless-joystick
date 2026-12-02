#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DWGC 预研 · 阶跃响应抓取脚本

用 pyserial 直接读 COM 口（115200 8N1），把固件吐出的 CSV 落盘，并在结束时
顺手打印一份"肉眼可见"的摘要。

固件输出格式（8 列）：
    seq,x,y,trig,xmv,ymv,tmv,xema
其中：
    seq   - 100Hz 节拍计数，时间 t(s) = seq / 100
    xmv   - 光敏原始码值（0~4095），阶跃就发生在这里
    xema  - 一阶低通后的电压（mV），用来算上升时间

用法：
    python step_capture.py --port COM5 --seconds 20 --out step.csv
"""

import argparse
import csv
import sys
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM5")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--seconds", type=float, default=20.0)
    ap.add_argument("--out", default="D:\\DWGC\\_prestudy\\step.csv")
    args = ap.parse_args()

    try:
        import serial
    except ImportError:
        print("缺少 pyserial：pip install pyserial")
        return 2

    rows = []
    try:
        ser = serial.Serial(args.port, args.baud, timeout=0.2)
    except Exception as e:
        print(f"打开 {args.port} 失败：{e}")
        print("如果 SSCOM 还开着，请先点『关闭串口』再试。")
        return 1

    print(f"已打开 {args.port} @ {args.baud}，抓取 {args.seconds:.0f} 秒……")
    t0 = time.time()
    last_print = 0.0
    try:
        while time.time() - t0 < args.seconds:
            line = ser.readline().decode("ascii", errors="ignore").strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(",")
            if len(parts) != 8:
                continue
            try:
                vals = [int(p) for p in parts]
            except ValueError:
                continue
            rows.append(vals)
            now = time.time() - t0
            if now - last_print > 2.0:
                last_print = now
                print(f"  {now:5.1f}s  已收 {len(rows):5d} 行  xmv={vals[4]:4d}  xema={vals[7]:4d}mV")
    finally:
        ser.close()

    if not rows:
        print("一行都没收到，检查串口、波特率或固件是否在跑。")
        return 1

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["seq", "x", "y", "trig", "xmv", "ymv", "tmv", "xema_mv"])
        w.writerows(rows)

    print(f"\n共 {len(rows)} 行（约 {len(rows)/50:.1f}s @50Hz），已存 {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
