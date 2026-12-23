"""DWGC 体感摇杆 —— 心跳往返时间（RTT）统计 v1.1

读固件 v0.9.16 起的串口日志，解析 `# rtt=12.345 ms`（'l' 命令逐包打印）
与 `# hz=... rtt_us min=.. avg=.. max=.. n=..`（每秒汇总），计算 M12/M13：

  M12 端到端延迟（验收判据，方案书表1）：P50 ≤15 ms、P95 ≤28 ms、最大 ≤45 ms
  M13 延迟抖动（验收判据，方案书表1）：  σ ≤8 ms、峰峰 ≤30 ms
  收紧目标（不参与验收判定，仅作过程参考）：P95 ≤22 ms、max ≤35 ms、σ ≤4 ms、峰峰 ≤20 ms

v1.1（2026-12-23）：验收判据由硬编码的收紧值（22/35/4/20）改为方案书表1 口径
（15/28/45、σ8/峰峰30）；旧值保留为「收紧目标」另起一行打印，不参与判定。
原因：同一份日志按收紧值会判"未达标"、按方案书判"达标"，两侧结论冲突。

**口径**：单向延迟 ≈ RTT/2（假设上下行路径对称）。报文内不做时间戳，
因为设备与 PC 时钟无共同原点，50 ppm 晶振偏差 10 min 即漂 30 ms，
单次 offset 校准撑不到 M14 要求的连续 10 min。详见 config.h / .ino 的 v0.9.16 注释。

用法：
  python rtt_stats.py _t/serial_5m_rtt.log
  python rtt_stats.py _t/serial_5m_rtt.log --raw      # 只按往返值报，不折半
  python rtt_stats.py _t/serial_5m_rtt.log --plot _t/rtt_5m.png
"""
import argparse
import re
import statistics
import sys

DETAIL = re.compile(r"#\s*rtt=([0-9]+(?:\.[0-9]+)?)\s*ms")
SUMMARY = re.compile(
    r"#\s*hz=.*?rtt_us\s+min=(\d+)\s+avg=(\d+)\s+max=(\d+)\s+n=(\d+)")


def load(path, use_summary):
    """返回 (往返毫秒列表, 汇总行数)。有逐包明细就只用明细——混着算会让 n 变大、分布失真。"""
    detail, summary = [], []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = DETAIL.search(line)
            if m:
                detail.append(float(m.group(1)))
                continue
            if use_summary:
                s = SUMMARY.search(line)
                if s and int(s.group(4)) > 0:
                    summary.append((int(s.group(1)) / 1000.0,
                                    int(s.group(2)) / 1000.0,
                                    int(s.group(3)) / 1000.0))
    if detail:
        return detail, 0
    # 没有明细时，用每秒 min/avg/max 三个点近似，仅作兜底（分布会被低估）
    flat = [x for trip in summary for x in trip]
    return flat, len(summary)


def pct(vals, p):
    """线性插值分位数，与 numpy 默认口径一致。"""
    if not vals:
        return float("nan")
    xs = sorted(vals)
    k = (len(xs) - 1) * p / 100.0
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--raw", action="store_true", help="按往返时间统计，不折半")
    ap.add_argument("--plot", metavar="PNG", help="输出直方图")
    args = ap.parse_args()

    vals, nsum = load(args.log, use_summary=True)
    if len(vals) < 10:
        sys.exit("样本不足（%d 个）。先用串口发 l 打开明细，再跑一轮。" % len(vals))

    k = 1.0 if args.raw else 0.5          # 往返 → 单向
    v = [x * k for x in vals]
    sd = statistics.pstdev(v)
    p50, p95, mx = pct(v, 50), pct(v, 95), max(v)
    pp = max(v) - min(v)

    label = "RTT" if args.raw else "单向延迟(RTT/2)"
    print("%s  n=%d  样本来源=%s" % (label, len(v),
                                  "逐包 # rtt=" if nsum == 0 else "每秒汇总（近似，分布会偏低）"))
    print("  P50 = %.2f ms   P95 = %.2f ms   max = %.2f ms" % (p50, p95, mx))
    print("  σ   = %.2f ms   峰峰 = %.2f ms" % (sd, pp))
    print("  min = %.2f ms   avg = %.2f ms" % (min(v), statistics.fmean(v)))
    print("")
    # v1.1（2026-12-23）：验收判据改为方案书表1 口径（M12 15/28/45，M13 σ8/峰峰30）；
    # 原脚本硬编码的 22/35/4/20 属于收紧目标，保留另起一行打印，不参与验收判定。
    print("  M12  P50≤15  P95≤28  max≤45 : %s   [验收判据·方案书表1]"
          % ("达标" if (p50 <= 15 and p95 <= 28 and mx <= 45) else "未达标"))
    print("  M13  σ≤8  峰峰≤30          : %s   [验收判据·方案书表1]"
          % ("达标" if (sd <= 8 and pp <= 30) else "未达标"))
    print("  M12  P50≤15  P95≤22  max≤35 : %s   [收紧目标，不参与验收判定]"
          % ("达标" if (p50 <= 15 and p95 <= 22 and mx <= 35) else "未达标"))
    print("  M13  σ≤4  峰峰≤20          : %s   [收紧目标，不参与验收判定]"
          % ("达标" if (sd <= 4 and pp <= 20) else "未达标"))

    if args.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
        plt.rcParams["axes.unicode_minus"] = False
        fig, ax = plt.subplots(figsize=(7, 4), dpi=130)
        ax.hist(v, bins=30, color="#4a90d9", edgecolor="white")
        ax.axvline(15, color="#d9534f", ls="--", lw=1, label="M12 P50 上限 15 ms")
        ax.set_xlabel("%s (ms)" % label)
        ax.set_ylabel("样本数")
        ax.set_title("心跳往返估计：n=%d, P50=%.1f, P95=%.1f, max=%.1f ms"
                     % (len(v), p50, p95, mx))
        ax.legend()
        fig.tight_layout()
        fig.savefig(args.plot)
        print("\n图已存：%s" % args.plot)


if __name__ == "__main__":
    main()
