"""DWGC 体感摇杆 —— 时延与抖动统计 v0.1

读取 udp_recv.py / 串口 CSV，计算：采样间隔均值、抖动标准差、
丢包率，并输出直方图 PNG（指标书 M2“端到端时延”、M3“抖动”用）。

用法：python latency_stats.py udp_log.csv [输出图片]
"""
import csv
import statistics
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# 中文字体，否则标题与图例的中文会变成方块
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def load(path):
    t, seq, lost = [], [], []
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                t.append(float(row["t_ms"]))
                seq.append(int(row["seq"]))
                lost.append(int(row.get("lost", 0)))
            except (KeyError, ValueError):
                continue
    return t, seq, lost


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "udp_log.csv"
    png = sys.argv[2] if len(sys.argv) > 2 else "latency_hist.png"

    t, seq, lost = load(path)
    if len(t) < 20:
        print("数据不足 20 条，先跑一段再统计。")
        return

    dt = [(t[i + 1] - t[i]) for i in range(len(t) - 1)]
    mean = statistics.fmean(dt)
    std = statistics.pstdev(dt)
    p95 = sorted(dt)[int(len(dt) * 0.95)]
    loss = lost[-1] if lost else 0
    rate = 1000.0 / mean if mean > 0 else 0

    print(f"包数 {len(t)}  时长 {(t[-1] - t[0]) / 1000:.1f} s")
    print(f"实际刷新率 {rate:.1f} Hz  标称 50 Hz")
    print(f"间隔均值 {mean:.2f} ms  标准差 {std:.2f} ms  P95 {p95:.2f} ms")
    print(f"丢包 {loss} 包  丢包率 {loss / max(len(t) + loss, 1):.2%}")

    fig, ax = plt.subplots(figsize=(7, 4), dpi=130)
    ax.hist(dt, bins=40, color="#1a73e8", alpha=0.75, edgecolor="white")
    ax.axvline(mean, color="#d93025", ls="--", lw=1, label=f"均值 {mean:.1f} ms")
    ax.set_xlabel("相邻包间隔 (ms)")
    ax.set_ylabel("包数")
    ax.set_title(f"UDP 到包间隔分布（抖动 σ={std:.2f} ms）")
    ax.legend()
    fig.tight_layout()
    fig.savefig(png)
    print(f"直方图已保存：{png}")


if __name__ == "__main__":
    main()
