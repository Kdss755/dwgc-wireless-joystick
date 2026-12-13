#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M29 续航长跑记录（8 h）：只听 UDP 心跳，不写大 CSV。

为什么不用 udp_recv.py：那个按 100 Hz 逐帧落盘，8 h 约 170 MB；
续航只需要"有没有断、掉没掉线、电压曲线"，10 s 一行足够（2880 行）。

用法：
    python tools\\m29_soak.py                 # 默认 8 h，输出 _t/w0_m29_soak_<时间>.csv
    python tools\\m29_soak.py --sec 600       # 10 min 预演
    python tools\\m29_soak.py --sec 28800 --out D:\\DWGC\\_t\\m29_8h.csv

要点：
  * 自动回 ack（0xA7/0x01），否则固件 300 ms 判断线→回中，测的就不是真实状态；
  * 每 10 s 记一行：该窗口帧数/fps、设备 uptime、3V3 轨压、bat_low、clients、drift；
  * uptime 倒退 > 5 s 判"设备复位"，单独计数并打日志 —— 这是续航测试最怕的
    "看着在跑，其实半夜重启过"；
  * 中途掉线（连续 30 s 无包）也单独计数，最后汇总。
"""
import argparse
import csv
import socket
import struct
import sys
import time
from datetime import datetime

MAGIC = 0xA5
HB_MAGIC = 0xA6
ACK = bytes([0xA7, 0x01])
FMT = "<BBHhhhhhBB"
HB_UNPACK = struct.Struct("<BBHIHBBBBBB")
PORT = 4210
RCVBUF = 2 * 1024 * 1024
WIN_S = 10.0
SILENCE_S = 30.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sec", type=float, default=8 * 3600, help="总时长（秒），默认 28800")
    ap.add_argument("--out", default=None, help="输出 CSV")
    ap.add_argument("--port", type=int, default=PORT)
    a = ap.parse_args()

    out = a.out or f"D:\\DWGC\\_t\\w0_m29_soak_{datetime.now():%m%d_%H%M}.csv"

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, RCVBUF)
    sock.bind(("0.0.0.0", a.port))
    sock.settimeout(0.2)

    t_start = time.perf_counter()
    win_start = t_start
    frames = 0
    hb_up = None          # 最近一次心跳里的 uptime_ms
    up_prev = None
    rail = None
    low = None
    clients = None
    drift = None
    last_pkt = None

    resets = 0
    silences = 0
    silent_flag = False
    total_frames = 0

    rows = []
    print(f"# M29 soak: {a.sec/3600:.2f} h -> {out}")
    print("# 起跑线：确认板子接充电宝、电脑连着 DWGC-AP；本窗口别关。")

    def flush(now):
        nonlocal win_start, frames
        dur = max(now - win_start, 1e-6)
        fps = frames / dur
        row = [
            round(win_start - t_start, 1),
            frames, round(fps, 2),
            (hb_up // 1000) if hb_up is not None else "",
            rail if rail is not None else "",
            low if low is not None else "",
            clients if clients is not None else "",
            drift if drift is not None else "",
            resets, silences,
        ]
        rows.append(row)
        with open(out, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["t_s", "frames", "fps", "uptime_s", "rail_mv", "bat_low",
                        "clients", "drift", "resets", "silences"])
            w.writerows(rows)
        mark = "OK" if fps >= 90 else ("低" if fps >= 40 else "断续")
        print(f"[{win_start - t_start:8.0f}s] {frames:5d} 帧 {fps:6.2f} fps | "
              f"uptime {(hb_up//1000 if hb_up is not None else 0):6d} s | "
              f"rail {rail if rail is not None else 0:5d} mV | cli {clients} | {mark}",
              flush=True)
        win_start = now
        frames = 0

    try:
        while True:
            now = time.perf_counter()
            if now - t_start >= a.sec:
                break
            try:
                pkt, addr = sock.recvfrom(64)
            except socket.timeout:
                pkt = None
            except OSError:
                pkt = None
            if pkt:
                try:
                    sock.sendto(ACK, addr)
                except OSError:
                    pass
                last_pkt = now
                if pkt[0] == HB_MAGIC and len(pkt) >= 16:
                    _m, _i, _s, up, r, lo, mode, cli, dr, _f, _rs = HB_UNPACK.unpack(pkt[:16])
                    hb_up = up
                    rail, low, clients, drift = r, lo, cli, dr
                if pkt[0] == MAGIC and len(pkt) >= 16:
                    frames += 1
                    total_frames += 1
            # 复位判定：uptime 明显倒退
            if hb_up is not None:
                if up_prev is not None and hb_up + 5000 < up_prev:
                    resets += 1
                    print(f"!!! {now - t_start:.0f}s 设备复位：uptime {up_prev} -> {hb_up} ms",
                          flush=True)
                up_prev = hb_up if up_prev is None else max(up_prev, hb_up)
            # 静默判定：连续 30 s 无包记一次断链（恢复后再断开才算下一次）
            if last_pkt is not None and now - last_pkt > SILENCE_S:
                if not silent_flag:
                    silent_flag = True
                    silences += 1
                    print(f"!!! {now - t_start:.0f}s 静默超过 {SILENCE_S:.0f} s（断链）",
                          flush=True)
            if pkt and silent_flag:
                silent_flag = False
                print(f"# {now - t_start:.0f}s 恢复收包", flush=True)
            if now - win_start >= WIN_S:
                flush(now)
    except KeyboardInterrupt:
        print("\n# 手动中止")

    flush(time.perf_counter())
    sock.close()

    dur = time.perf_counter() - t_start
    print("\n================ M29 汇总 ================")
    print(f"时长          : {dur/3600:.2f} h（{dur:.0f} s）")
    print(f"总帧          : {total_frames}（平均 {total_frames/max(dur,1):.2f} fps）")
    print(f"设备 uptime   : {(hb_up//1000) if hb_up is not None else 0} s"
          f"（应 ≈ 时长 {dur:.0f} s，差太多说明中途复位过）")
    print(f"复位次数      : {resets}")
    print(f"轨压 rail_mv  : {rail} mV（bat_low={low}）")
    print(f"数据          : {out}")
    if hb_up is not None and dur > 60:
        ratio = (hb_up / 1000.0) / dur
        print(f"连续性        : uptime/时长 = {ratio:.3f}"
              f"（≥0.98 可判「未中断」，<0.95 说明中途重启/断链）")
    print("==========================================")


if __name__ == "__main__":
    sys.exit(main())
