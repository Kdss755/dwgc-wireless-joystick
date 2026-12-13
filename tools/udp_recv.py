"""DWGC 体感摇杆 —— UDP 数据落盘工具 v0.5

监听 UDP 4210，把 16 字节定长报文按行写入 CSV，并给出收包率 / 丢包归因。
v0.5（2026-12-12 夜，为补测 M18 心跳周期与 M19 带宽）：
  心跳帧（magic 0xA6）不再只用来回 ack，同时按行落盘到 <输出>_hb.csv，
  字段 t_mono_ms / hb_seq / uptime_ms / rail_mv / bat_low / mode / clients / drift。
  退出时打印心跳间隔的 min/avg/max 与总带宽，M18（100±10 ms）与 M19（≤1.8 kB/s）
  直接由这里判，不用再抓包。主 CSV 的 11 列格式未变，旧脚本照常可用。

v0.4 相对 v0.3 的改动（2026-12-10，针对 udp_log.csv 复核发现的问题）：
  1) 时间轴改用单调时钟 time.perf_counter()，CSV 末尾新增 t_mono_ms 列；
     t_ms 仍是墙钟（兼容旧脚本），但任何间隔/抖动计算都用 t_mono_ms。
  2) socket 接收缓冲提到 2 MB，避免秒级卡顿就把内核队列冲爆。
  3) 收包循环只做 recv + 入队，落盘/统计/打印全部交给独立线程。
     v0.3 在循环里每秒 flush + print，控制台被点选（QuickEdit）或杀软扫盘
     就会把整个循环冻住几秒，表现成"同一毫秒里 seq 突然跳掉"的假丢包。
  4) 丢包归因：区分"同毫秒跳变"（dt<=0.5 ms，收端缓冲丢）与"真断流"（dt 大）。
  5) gap 上限保护：>5000 的跳变视为乱序/重连，单独计入乱序，不再一口气
     记 65535 个丢包。

用法：python udp_recv.py [输出文件] [监听端口]
"""
import csv
import queue
import socket
import struct
import sys
import threading
import time

MAGIC = 0xA5
HB_MAGIC = 0xA6
ACK_MAGIC = 0xA7
ACK = bytes([ACK_MAGIC, 0x01])
FMT = "<BBHhhhhhBB"        # magic id seq x y x2 y2 trig buttons vbat
SIZE = struct.calcsize(FMT)
assert SIZE == 16, "报文必须 16 字节，与固件 PACKET_SIZE 一致"
HB_FMT = "<BBHIHBBBBBB"
assert struct.calcsize(HB_FMT) == 16, "心跳必须 16 字节，与固件 HB_SIZE 一致"

HEADER = ["t_ms", "seq", "x", "y", "x2", "y2", "trig", "buttons", "vbat", "lost", "t_mono_ms"]
HB_HEADER = ["t_mono_ms", "hb_seq", "uptime_ms", "rail_mv", "bat_low", "mode", "clients", "drift"]
HB_UNPACK = struct.Struct("<BBHIHBBBBBB")   # magic id seq uptime_ms rail_mv bat_low mode clients drift flags rsv
GAP_GUARD = 5000          # 超过这个跳变一律当乱序/重连，不计入丢包
RCVBUF_BYTES = 2 * 1024 * 1024

stats = {
    "total": 0, "lost": 0, "lost_zero_dt": 0, "lost_flow": 0,
    "reorder": 0, "hb": 0, "dup": 0, "last_mono": None,
    "hb_prev_mono": None, "hb_gap_n": 0, "hb_gap_sum": 0.0,
    "hb_gap_min": None, "hb_gap_max": 0.0,
}
stats_lock = threading.Lock()
stop_flag = threading.Event()


def writer_loop(path: str, hb_path: str, q: "queue.Queue", t_start: float) -> None:
    """唯一写盘/打印线程：recv 循环永远不会因为磁盘或控制台阻塞。
    队列里是 ('D', 数据行) 与 ('H', 心跳行) 两类，分别写主 CSV 与 *_hb.csv。"""
    with open(path, "w", newline="", encoding="utf-8", buffering=1 << 20) as fh, \
         open(hb_path, "w", newline="", encoding="utf-8", buffering=1 << 16) as fh_hb:
        w = csv.writer(fh)
        w_hb = csv.writer(fh_hb)
        w.writerow(HEADER)
        w_hb.writerow(HB_HEADER)
        last_flush = time.perf_counter()
        last_print = last_flush
        while not stop_flag.is_set() or not q.empty():
            try:
                item = q.get(timeout=0.2)
            except queue.Empty:
                item = None
            if item is not None:
                kind, row = item
                if kind == "H":
                    w_hb.writerow(row)
                else:
                    w.writerow(row)
            now = time.perf_counter()
            if now - last_flush >= 2.0:
                fh.flush()                  # 2 s 落一次盘，进程被杀最多丢 2 s
                fh_hb.flush()
                last_flush = now
            if now - last_print >= 2.0:
                last_print = now
                with stats_lock:
                    s = dict(stats)
                tot = s["total"]
                lost = s["lost"]
                silent = 0.0 if s["last_mono"] is None else (now - s["last_mono"])
                hb_gap = (s["hb_gap_sum"] / s["hb_gap_n"]) if s["hb_gap_n"] else 0.0
                print(
                    "收 %d 包  丢 %d 包  丢包率 %.2f%%  | 同毫秒丢 %d  真断流丢 %d"
                    "  | ack %d（平均间隔 %.1f ms）  乱序 %d  重复 %d  静默 %.1fs  运行 %.0fs"
                    % (tot, lost, 100.0 * lost / max(tot + lost, 1),
                       s["lost_zero_dt"], s["lost_flow"],
                       s["hb"], hb_gap, s["reorder"], s["dup"], silent, now - t_start),
                    flush=True,
                )


def main() -> None:
    # 可选 --sec N：跑满 N 秒自动收尾并打印统计。Windows 下 Ctrl+C 常直接
    # 杀死进程、跳过 finally，导致看不到 M18/M19 结论，所以给一条"不用 Ctrl+C"的路。
    argv = list(sys.argv[1:])
    secs = 0.0
    if "--sec" in argv:
        i = argv.index("--sec")
        if i + 1 < len(argv):
            secs = float(argv[i + 1])
        del argv[i:i + 2]

    # --no-ack-after S：前 S 秒正常回 ack，之后停止回。用于 M17「断线回中」等效试验：
    # 固件判据①只认 ack（ACK_TIMEOUT_MS=300），停 ack 即等价于"链路断了"，
    # 但 Wi-Fi 还在、本机还能继续收包 —— 于是能在一条连续记录里看到
    # "推杆值 → 全 0" 的切换时刻，精确算出回中延迟，不用真的断网。
    no_ack_after = 0.0
    if "--no-ack-after" in argv:
        i = argv.index("--no-ack-after")
        if i + 1 < len(argv):
            no_ack_after = float(argv[i + 1])
        del argv[i:i + 2]
    out = argv[0] if len(argv) > 0 else "udp_log.csv"
    port = int(argv[1]) if len(argv) > 1 else 4210
    stem, dot, ext = out.rpartition(".")
    hb_out = f"{stem}_hb.{ext}" if dot else f"{out}_hb.csv"

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, RCVBUF_BYTES)
        real_buf = sock.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
    except OSError:
        real_buf = 0
    sock.bind(("0.0.0.0", port))
    sock.settimeout(0.5)

    print(f"监听 0.0.0.0:{port} -> {out}（数据） / {hb_out}（心跳）"
          f"（接收缓冲 {real_buf // 1024} KB，Ctrl+C 结束）")
    if no_ack_after > 0:
        print(f"模式：前 {no_ack_after:.0f} s 回 ack，之后停回（M17 断线回中试验）"
              f" —— 停 ack 时请继续保持推杆不动")

    q: "queue.Queue" = queue.Queue()
    t_start = time.perf_counter()
    th = threading.Thread(target=writer_loop, args=(out, hb_out, q, t_start), daemon=True)
    th.start()

    last_seq = None
    last_mono = None
    try:
        while True:
            if secs and (time.perf_counter() - t_start) >= secs:
                print(f"\n已跑满 {secs:.0f} s，自动收尾……")
                break
            try:
                pkt, addr = sock.recvfrom(2048)
            except socket.timeout:
                if secs and (time.perf_counter() - t_start) >= secs:
                    print(f"\n已跑满 {secs:.0f} s，自动收尾……")
                    break
                continue
            if len(pkt) < 2:
                continue

            # 心跳：立刻回 ack，固件靠这个判 300 ms 级断线（M15）
            # v0.5：同时落盘并统计间隔，M18 靠它判定，不再需要额外抓包
            if pkt[0] == HB_MAGIC:
                ack_off = no_ack_after > 0 and (time.perf_counter() - t_start) >= no_ack_after
                if ack_off and not stats.get("ack_off_flag"):
                    with stats_lock:
                        stats["ack_off_flag"] = True
                    print(f"\n>>> 第 {time.perf_counter() - t_start:.1f} s：已停止回 ack，"
                          f"固件应在 300 ms 后回中\n", flush=True)
                if not ack_off:
                    try:
                        sock.sendto(ACK, addr)
                    except OSError:
                        pass
                mono = time.perf_counter()
                hb_seq = None
                hb_row = None
                if len(pkt) >= 16:
                    (_mg, _id, hb_seq, up, rail, low, mode, cli, drift,
                     _fl, _rsv) = HB_UNPACK.unpack(pkt[:16])
                    hb_row = (round(mono * 1000, 3), hb_seq, up, rail,
                              low, mode, cli, drift)
                with stats_lock:
                    stats["hb"] += 1
                    if stats["hb_prev_mono"] is not None:
                        gap = (mono - stats["hb_prev_mono"]) * 1000.0
                        if gap < 1000:      # 超过 1 s 视为停发/重连，不计入间隔统计
                            stats["hb_gap_n"] += 1
                            stats["hb_gap_sum"] += gap
                            stats["hb_gap_max"] = max(stats["hb_gap_max"], gap)
                            stats["hb_gap_min"] = gap if stats["hb_gap_min"] is None \
                                else min(stats["hb_gap_min"], gap)
                    stats["hb_prev_mono"] = mono
                if hb_row is not None:
                    q.put(("H", hb_row))
                continue

            if len(pkt) < SIZE:
                continue
            magic, dev, seq, x, y, x2, y2, trig, btn, vbat = struct.unpack(FMT, pkt[:SIZE])
            if magic != MAGIC:
                continue

            mono = time.perf_counter()
            dt_ms = 0.0 if last_mono is None else (mono - last_mono) * 1000.0

            with stats_lock:
                if last_seq is not None:
                    gap = (seq - last_seq) & 0xFFFF
                    if gap == 0:
                        stats["dup"] += 1
                    elif gap == 1:
                        pass
                    elif gap > GAP_GUARD:
                        stats["reorder"] += 1       # 乱序/重连，不当丢包
                    else:
                        stats["lost"] += gap - 1
                        if dt_ms <= 0.5:
                            stats["lost_zero_dt"] += gap - 1
                        else:
                            stats["lost_flow"] += gap - 1
                stats["total"] += 1
                stats["last_mono"] = mono
                lost_total = stats["lost"]
                last_seq = seq
                last_mono = mono

            q.put(("D", (round(time.time() * 1000, 1), seq, x, y, x2, y2, trig, btn,
                         round(vbat / 10.0, 1), lost_total, round(mono * 1000, 3))))
    except KeyboardInterrupt:
        pass
    finally:
        stop_flag.set()
        th.join(timeout=5)
        try:
            sock.close()
        except OSError:
            pass
        elapsed = time.perf_counter() - t_start
        with stats_lock:
            s = dict(stats)
        print("\n已停止，数据已写入：")
        print(f"  数据 : {out}")
        print(f"  心跳 : {hb_out}")
        if s["total"] == 0 and s["hb"] == 0:
            # 0 包保护：0 B 当然 ≤1.8 kB/s，不拦住就会印出假的「M19 达标」
            print("  ⚠ 本次 0 个包（数据 0 / 心跳 0）：数据无效，M18、M19 均不得判定。")
            print("    按这个顺序查：① 固件是否 BOTH 模式（串口发 m 看回显）")
            print("                  ② 电脑是否连上 DWGC-AP、且拿到 192.168.4.2（ipconfig）")
            print("                  ③ ping 192.168.4.1 是否通（不通就是没连上热点）")
            print("                  ④ 防火墙是否拦了 python 的 UDP 4210 入站")
            print("                  ⑤ 串口 # hz 行的 tx= 是否为 100 左右")
        else:
            fps = (s["total"] / elapsed) if elapsed > 0 else 0.0
            # v0.6（2026-12-13）：低帧率保护。
            #   起因：一次抓包只有 270 帧 / 30.3 s（8.9 fps），板子大部分时间在待机停发，
            #   但脚本照样印出「M18 达标 / M19 达标」——因为 M19 是上限判据（发得越少越"达标"），
            #   0 包保护又只挡得住 0。低帧率说明设备没在正常工作，两项都不能判。
            if fps < 90.0:
                print(f"  ⚠ 帧率只有 {fps:.1f} fps（稳态应为 ≈100 fps）："
                      f"本次非稳态，M18、M19 均不得判定。")
                print(f"    （收到 {s['total']} 数据帧 / {elapsed:.1f} s，心跳 {s['hb']} 帧）")
                print("    最常见原因：板子 30 s 无操作已进待机、停发数据流。")
                print("    测前先在串口发 s 关掉待机（回显 # idle: off），再开始抓包。")
            else:
                if s["hb_gap_n"]:
                    avg = s["hb_gap_sum"] / s["hb_gap_n"]
                    lo = s["hb_gap_min"]
                    hi = s["hb_gap_max"]
                    mark = "达标" if (abs(avg - 100) <= 10 and 90 <= lo and hi <= 110) else "未达标/需复核"
                    print(f"  M18 心跳周期：平均 {avg:.2f} ms，{lo:.2f}—{hi:.2f} ms，"
                          f"{s['hb_gap_n']} 个间隔 → {mark}（判据 100±10 ms）")
                else:
                    print("  M18 心跳周期：样本不足（没有连续心跳）")
                bytes_total = (s["total"] + s["hb"]) * 16
                if elapsed > 0:
                    rate = bytes_total / elapsed
                    print(f"  M19 带宽：{rate / 1000.0:.2f} kB/s"
                          f"（{bytes_total} B / {elapsed:.1f} s，含心跳 {s['hb']} 帧）"
                          f" → {'达标' if rate <= 1800 else '超限'}（判据 ≤1.8 kB/s；"
                          f"0 包一律不算达标）")
        print("  主 CSV 11 列格式未变，旧脚本照常可用。")


if __name__ == "__main__":
    main()
