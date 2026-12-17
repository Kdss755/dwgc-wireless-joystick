#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DWGC T10 体感 0xAA 复抓脚本（v0.9.43 及以上）

用法（先手动让电脑连上 DWGC-AP）：
    python t10_vibe_recapture.py                 # 默认抓 20 秒
    python t10_vibe_recapture.py 30              # 抓 30 秒
    python t10_vibe_recapture.py 30 D:\\DWGC\\_t\\my.csv

脚本做什么：
  1. 检查当前 Windows WLAN 是不是连在 DWGC-AP（不会自动切网）；
  2. 绑定 UDP 4210，等板子发 0xA5（若板子在待机，提示你推一下摇杆/按按键唤醒）；
  3. 收到后预热 1.5 s，再抓 N 秒，期间对 0xA6 心跳回 0xA7 01；
  4. 落盘 CSV，并自动分析：
       - 0xAA 收包均值 / 活跃秒中位 / 每秒表；
       - 0xA5 序列号跨度 → 推算板子发送节拍与链路丢包；
       - AA:A5 比例（设计 10:1）与 100 ms 间隔分布；
       - 输出结论，并写同名 .summary.txt 方便回传。
"""
import argparse
import csv
import os
import re
import socket
import struct
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime

UDP_PORT = 4210
HOST_IP = "192.168.4.2"
SSID_WANTED = "DWGC-AP"


def safe_decode(b: bytes) -> str:
    for enc in ("utf-8", "gbk", "mbcs", "latin-1"):
        try:
            return b.decode(enc)
        except Exception:
            pass
    return b.decode("latin-1", "replace")


def get_wlan_ssids():
    """返回 (ssids 列表, 错误文本或原始输出)。"""
    try:
        p = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"],
            capture_output=True,
            timeout=5,
        )
        txt = safe_decode(p.stdout) + "\n" + safe_decode(p.stderr)
    except Exception as e:
        return None, f"无法调用 netsh: {e}"
    ssids = []
    for line in txt.splitlines():
        m = re.match(r"^\s*SSID\s*[:：]\s*(.+?)\s*$", line, re.I)
        if m:
            s = m.group(1).strip()
            if s not in ssids:
                ssids.append(s)
    return ssids, txt


def local_ip_toward_ap():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.settimeout(0.3)
        s.connect((HOST_IP, UDP_PORT))
        return s.getsockname()[0]
    except Exception:
        return None
    finally:
        s.close()


def fmt(x, nd=2):
    return f"{x:.{nd}f}"


def pct(a, b):
    return (100.0 * a / b) if b else 0.0


def analyze(rows, secs, t0):
    """rows: list of dict(t, magic, seq, pitch, roll, omega, status, length, hex)"""
    a5 = [r for r in rows if r["magic"] == "A5"]
    aa = [r for r in rows if r["magic"] == "AA"]
    a6 = [r for r in rows if r["magic"] == "A6"]
    other = [r for r in rows if r["magic"] not in ("A5", "AA", "A6")]

    dur_s = max(0.001, (rows[-1]["t"] - t0) if rows else 0.0)
    # 用整个抓包窗口时长更公平（含末尾空档）
    dur_wall = max(0.001, secs)

    span_s = (a5[-1]["t"] - a5[0]["t"]) if len(a5) >= 2 else 0.0
    a5_fps = len(a5) / dur_wall
    aa_fps = len(aa) / dur_wall
    a6_fps = len(a6) / dur_wall

    # A5 序列号跨度（16 位回绕）
    seq_span = 0
    seq_resets = 0
    for i in range(1, len(a5)):
        d = (a5[i]["seq"] - a5[i - 1]["seq"]) & 0xFFFF
        if 0 < d < 1000:
            seq_span += d
        elif d >= 1000:
            seq_resets += 1
    a5_sent_est = seq_span + 1 if seq_span > 0 else len(a5)
    a5_loss = max(0.0, (1.0 - len(a5) / a5_sent_est) * 100.0) if a5_sent_est else 0.0
    a5_tx_rate = (seq_span / span_s) if span_s > 0.01 else 0.0
    aa_expected_by_seq = seq_span / 10.0 if seq_span else 0.0
    aa_cover = pct(len(aa), aa_expected_by_seq)
    ratio = (len(aa) / len(a5)) if a5 else 0.0

    # 逐秒 bin（从抓包起点 t0 的整数秒）
    bins = defaultdict(lambda: {"a5": 0, "a6": 0, "aa": 0})
    for r in rows:
        if r["magic"] in ("A5", "A6", "AA"):
            k = int(r["t"] // 1.0)
            bins[k][r["magic"].lower()] += 1
    n_bins = int(dur_wall) + 1
    full_bins = []
    for k in range(n_bins):
        b = bins.get(k, {"a5": 0, "a6": 0, "aa": 0})
        full_bins.append({"sec": k, "a5": b["a5"], "a6": b["a6"], "aa": b["aa"]})
    active = [b for b in full_bins if b["a5"] > 0]
    act_aa = sorted([b["aa"] for b in active])
    act_a5 = sorted([b["a5"] for b in active])
    med_aa = act_aa[len(act_aa) // 2] if act_aa else 0
    med_a5 = act_a5[len(act_a5) // 2] if act_a5 else 0
    clean_bins = sorted(
        [b for b in full_bins if b["a5"] >= 90],
        key=lambda x: (-x["a5"], -x["aa"]),
    )[:8]

    # AA 间隔
    gaps = []
    for i in range(1, len(aa)):
        gaps.append((aa[i]["t"] - aa[i - 1]["t"]) * 1000.0)
    gaps_sorted = sorted(gaps)
    gap_med = gaps_sorted[len(gaps_sorted) // 2] if gaps_sorted else 0.0
    gap_p95 = gaps_sorted[int(0.95 * (len(gaps_sorted) - 1))] if gaps_sorted else 0.0
    g70_130 = sum(1 for g in gaps if 70 <= g <= 130)
    g170_230 = sum(1 for g in gaps if 170 <= g <= 230)

    # AA 数据范围/字段
    aa_status = defaultdict(int)
    aa_pitch = [r["pitch"] for r in aa if r["pitch"] is not None]
    aa_roll = [r["roll"] for r in aa if r["roll"] is not None]
    aa_omega = [r["omega"] for r in aa if r["omega"] is not None]
    for r in aa:
        if r["status"] is not None:
            aa_status[r["status"]] += 1

    sample_enough = (len(a5) >= 500 and len(aa) >= 50 and dur_wall >= 10.0)
    ratio_ok = 0.088 <= ratio <= 0.112
    direct_ok = (9.0 <= aa_fps <= 11.0) and (a5_loss <= 5.0)
    if not sample_enough:
        verdict = "样本不足：需至少抓 10 s、A5≥500、AA≥50；请加长时长或先唤醒板子后重抓"
        ok = False
    elif direct_ok:
        verdict = "✅ 通过：收包约 10 帧/s，且 0xA5 丢包 ≤5%"
        ok = True
    elif ratio_ok and 8.0 <= med_aa <= 12.0:
        verdict = (
            "⚠ 节拍对（AA:A5≈10:1，活跃秒 AA 中位≈%.0f），但绝对收包帧率 %.2f fps / A5 丢包 %.1f%% 不满足“绝对 10 帧/s”的判决；"
            "先排除链路/空档再重抓（确认电脑 IP=192.168.4.2、关自动切网/省电、靠近板子）" % (med_aa, aa_fps, a5_loss)
        )
        ok = False
    else:
        verdict = "❌ 未通过/数据异常：AA:A5=%.3f，AA 收包 %.2f fps，A5 丢包 %.1f%%" % (ratio, aa_fps, a5_loss)
        ok = False

    lines = []
    lines.append("DWGC T10 体感 0xAA 复抓汇总")
    lines.append("生成时间: %s" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    lines.append("抓包窗口: %.1f s（预热后）" % dur_wall)
    lines.append("")
    lines.append("[收包计数]")
    lines.append("A5(100Hz轴帧): %d 条  -> 收包 %.2f 帧/s  (窗口 %.1fs)" % (len(a5), a5_fps, dur_wall))
    lines.append("A6(100ms心跳): %d 条  -> 收包 %.2f 帧/s" % (len(a6), a6_fps))
    lines.append("AA(体感0xAA):  %d 条  -> 收包 %.2f 帧/s" % (len(aa), aa_fps))
    lines.append("其他/未知 magic: %d 条" % len(other))
    lines.append("")
    lines.append("[A5 序列号与链路丢包推算]")
    lines.append("A5 seq 跨度: %d（seq 重置次数 %d），按跨度估计板子发送 %.2f 帧/s" % (seq_span, seq_resets, a5_tx_rate))
    lines.append("估计板子发 A5: %d 条，实收 %d 条，丢包 %.1f%%" % (a5_sent_est, len(a5), a5_loss))
    lines.append("按 seq 跨度推期望 AA(1/10): %.1f 条，实收 %d 条，覆盖率 %.1f%%" % (aa_expected_by_seq, len(aa), aa_cover))
    lines.append("AA:A5 实收比 = %.4f（设计 10:1 -> 0.1000）" % ratio)
    lines.append("")
    lines.append("[活跃秒与 AA 节拍]")
    lines.append("有 A5 的活跃秒数: %d / %d；每秒 A5 中位 %d；每秒 AA 中位 %.0f（min %d / max %d）" % (
        len(active), len(full_bins), med_a5, med_aa,
        min(act_aa) if act_aa else 0, max(act_aa) if act_aa else 0))
    if gaps:
        lines.append("AA 相邻间隔: min %.1f / P50 %.1f / P95 %.1f / max %.1f ms；70~130ms %d 个，170~230ms %d 个" % (
            min(gaps), gap_med, gap_p95, max(gaps), g70_130, g170_230))
    else:
        lines.append("AA 相邻间隔: 样本不足")
    lines.append("")
    if clean_bins:
        lines.append("[最干净的 1 秒窗口（A5 收包最多）]")
        for b in clean_bins:
            lines.append("  第 %2d 秒: A5=%3d  A6=%2d  AA=%2d" % (b["sec"], b["a5"], b["a6"], b["aa"]))
        lines.append("")
    lines.append("[0xAA 字段检查]")
    if aa and aa_pitch and aa_roll and aa_omega:
        lines.append("pitch/roll 范围: %d..%d / %d..%d" % (
            min(aa_pitch), max(aa_pitch), min(aa_roll), max(aa_roll)))
        lines.append("omega max: %d dps；status 计数: %s" % (
            max(aa_omega), ", ".join("%d:%d" % kv for kv in sorted(aa_status.items()))))
        nz = [abs(x) for x in aa_pitch + aa_roll if x != 0]
        if nz:
            lines.append("pitch/roll 最小非零绝对值: %d（死区应为 6°）" % min(nz))
    else:
        lines.append("未收到有效的 0xAA 字段（可能没收到 0xAA 或帧太短）")
    lines.append("")
    lines.append("[结论]")
    lines.append(verdict)
    lines.append("")
    lines.append("[逐秒表]")
    lines.append("sec,A5,A6,AA")
    for b in full_bins:
        lines.append("%d,%d,%d,%d" % (b["sec"], b["a5"], b["a6"], b["aa"]))
    return lines, ok, {
        "verdict": verdict,
        "a5_fps": a5_fps,
        "aa_fps": aa_fps,
        "a6_fps": a6_fps,
        "a5_loss": a5_loss,
        "ratio": ratio,
        "med_aa": med_aa,
        "med_a5": med_a5,
        "clean_bins": clean_bins,
    }


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="DWGC T10 体感 0xAA 复抓脚本")
    ap.add_argument("secs", nargs="?", type=float, default=20.0, help="预热后抓包秒数，默认 20")
    ap.add_argument("out", nargs="?", default=None, help="输出 CSV 路径（默认放在本脚本目录 t10_recheck_时间.csv）")
    ap.add_argument("--wait", type=float, default=45.0, help="等待板子唤醒/出数据的最大秒数，默认 45")
    ap.add_argument("--warmup", type=float, default=1.5, help="收到首包后的丢弃预热秒数，默认 1.5")
    ap.add_argument("--skip-ssid-check", action="store_true", help="不检查当前 WLAN 是否 DWGC-AP（排错用）")
    args = ap.parse_args()

    if args.secs < 5:
        print("抓包时长太短，建议至少 10 秒（默认 20 秒）。")
        return 2

    print("=" * 62)
    print(" DWGC T10 体感 0xAA 复抓脚本")
    print("=" * 62)

    # 1) 检查 SSID（只检查，不自动切网）
    ssids = []
    if not args.skip_ssid_check:
        ssids, raw = get_wlan_ssids()
        if ssids is None:
            print("[提示] %s；继续检测收包…" % raw)
        elif not ssids:
            print("[提示] 未从 netsh 读到 SSID（WLAN 未连接或服务不可用）；继续检测收包…")
        else:
            print("当前 WLAN SSID: %s" % ", ".join(ssids))
            if SSID_WANTED not in ssids:
                print("")
                print("❌ 当前没有连在 %s 上。请先手动把电脑 WLAN 连到 %s，再运行本脚本。" % (SSID_WANTED, SSID_WANTED))
                print("（脚本不会自动切网；连好后可用 ping 192.168.4.1 确认）")
                return 3

    # 2) 绑定 UDP 4210
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.bind(("0.0.0.0", UDP_PORT))
    except OSError as e:
        print("❌ 绑定 UDP %d 失败：%s" % (UDP_PORT, e))
        print("   请先关闭 DWGC_Host / udp_recv.py / 其他抓包脚本，再运行。")
        return 4
    s.settimeout(0.2)

    ip = local_ip_toward_ap()
    print("本机在 AP 网段的 IP: %s" % (ip if ip else "未知/不在 192.168.4.x"))
    if ip and ip != HOST_IP:
        print("⚠ 注意：本机 IP 是 %s，不是板子主发送目标 %s。若一直收不到包，请断开重连 %s 让 DHCP 重新发 .2。" % (ip, HOST_IP, SSID_WANTED))

    def recv_filtered():
        """收一个非 A7 包；遇到 A6 心跳就回 A7 01。返回 (pkt, addr, now)。"""
        try:
            pkt, addr = s.recvfrom(2048)
        except socket.timeout:
            return None, None, time.perf_counter()
        except OSError:
            return None, None, time.perf_counter()
        now = time.perf_counter()
        if pkt and pkt[0] == 0xA7:
            return None, None, now
        if pkt and pkt[0] == 0xA6:
            try:
                s.sendto(b"\xA7\x01", addr)
            except OSError:
                pass
        return pkt, addr, now

    # 3) 等待板子出 A5（必要时用户手动推摇杆唤醒）
    print("")
    print("等待板子数据流（若板子在 30 s 待机，请推一下摇杆或按一下按键唤醒；")
    print("也可先在串口发 s 关待机。等待最多 %.0f 秒）…" % args.wait)
    t_wait0 = time.perf_counter()
    last_nag = 0.0
    woke = False
    a5_count_wait = 0
    while time.perf_counter() - t_wait0 < args.wait:
        pkt, addr, now = recv_filtered()
        if pkt and pkt[0] == 0xA5:
            woke = True
            break
        el = time.perf_counter() - t_wait0
        if el - last_nag >= 5.0:
            last_nag = el
            print("  …已等待 %.0f s，还没收到 0xA5（推一下摇杆/按按键唤醒板子）" % el)
    if not woke:
        print("❌ %.0f 秒内没收到 0xA5。请检查：" % args.wait)
        print("   1. 电脑是否已连 DWGC-AP（ping 192.168.4.1 通不通）；本机 IP 是否为 192.168.4.2；")
        print("   2. 板子是否在待机（推摇杆/按键唤醒，或串口发 s）；")
        print("   3. 端口 4210 是否被别的程序占用（已保证本脚本绑定成功）。")
        return 5
    print("收到 0xA5，数据流已激活；预热 %.1f 秒后开始正式抓包…" % args.warmup)

    # 4) 预热（丢弃）
    t_warm_end = time.perf_counter() + args.warmup
    while time.perf_counter() < t_warm_end:
        recv_filtered()

    # 5) 正式抓包
    if args.out:
        out_path = os.path.abspath(args.out)
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        out_path = os.path.join(base_dir, "t10_recheck_%s.csv" % datetime.now().strftime("%Y%m%d_%H%M%S"))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    rows = []
    t0 = time.perf_counter()
    n_a5 = n_a6 = n_aa = n_other = 0
    last_print_t = t0
    print("")
    print("开始抓包 %.0f 秒 —— 保持电脑连着 DWGC-AP；需要时轻推摇杆防待机。" % args.secs)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["t_ms", "magic", "len", "seq_or_byte", "payload_hex", "pitch", "roll", "omega", "status", "rsv"])
        cap_end = t0 + args.secs
        while time.perf_counter() < cap_end:
            pkt, addr, now = recv_filtered()
            if pkt is None:
                continue
            t = now - t0
            if now - last_print_t >= 2.0:
                last_print_t = now
                print("  抓包中 %4.1f/%.0f s  A5=%d  A6=%d  AA=%d" % (t, args.secs, n_a5, n_a6, n_aa),
                      flush=True)
            m = pkt[0]
            if m == 0xA6:
                n_a6 += 1
                rows.append({"t": t, "magic": "A6", "seq": None, "pitch": None, "roll": None,
                             "omega": None, "status": None, "length": len(pkt), "hex": pkt.hex()})
                continue
            if m == 0xA5:
                n_a5 += 1
                seq = struct.unpack_from("<H", pkt, 2)[0] if len(pkt) >= 16 else None
                w.writerow([round(t * 1000, 1), "A5", len(pkt), seq, pkt.hex()])
                rows.append({"t": t, "magic": "A5", "seq": seq if seq is not None else 0, "pitch": None,
                             "roll": None, "omega": None, "status": None, "length": len(pkt), "hex": pkt.hex()})
                continue
            if m == 0xAA:
                n_aa += 1
                if len(pkt) >= 6:
                    pf, rf, wq, st, rv = struct.unpack_from("<bbBBB", pkt, 1)
                    w.writerow([round(t * 1000, 1), "AA", len(pkt), pkt[1], pkt.hex(),
                                pf, rf, wq * 4, st, rv])
                    rows.append({"t": t, "magic": "AA", "seq": pkt[1], "pitch": pf, "roll": rf,
                                 "omega": wq * 4, "status": st, "length": len(pkt), "hex": pkt.hex()})
                else:
                    w.writerow([round(t * 1000, 1), "AA", len(pkt), "SHORT", pkt.hex()])
                    rows.append({"t": t, "magic": "AA", "seq": None, "pitch": None, "roll": None,
                                 "omega": None, "status": None, "length": len(pkt), "hex": pkt.hex()})
                continue
            n_other += 1
            w.writerow([round(t * 1000, 1), "0x%02X" % m, len(pkt), "", pkt[:32].hex()])
            rows.append({"t": t, "magic": "0x%02X" % m, "seq": None, "pitch": None, "roll": None,
                         "omega": None, "status": None, "length": len(pkt), "hex": pkt.hex()})
        cap_wall = time.perf_counter() - t0
    print("抓包结束：窗口 %.1f s，A5=%d，A6=%d，AA=%d，其他=%d" % (cap_wall, n_a5, n_a6, n_aa, n_other))
    s.close()

    # 6) 分析
    lines, ok, st = analyze(rows, cap_wall, 0.0)
    header = []
    header.append("WLAN SSID: %s" % (", ".join(ssids) if ssids else "(未检查/未知)"))
    header.append("本机 IP: %s" % (ip or "未知"))
    header.append("CSV 文件: %s" % out_path)
    out_lines = lines[:2] + header + [""] + lines[2:]

    summary_path = os.path.splitext(out_path)[0] + ".summary.txt"
    with open(summary_path, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(out_lines) + "\n")

    # 控制台输出：核心统计 + 结论（逐秒表只放文件）
    print("")
    for ln in lines:
        if ln.startswith("[逐秒表]"):
            print("\n（逐秒表见 %s）" % summary_path)
            break
        print(ln)
        if ln.startswith("抓包窗口:"):
            print("WLAN SSID: %s" % (", ".join(ssids) if ssids else "(未检查/未知)"))
            print("本机 IP: %s" % (ip or "未知"))
            print("CSV 文件: %s" % out_path)
    print("")
    print("CSV   : %s" % out_path)
    print("汇总  : %s" % summary_path)
    print("判定  : %s" % ("通过" if ok else "未通过/待重抓"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())