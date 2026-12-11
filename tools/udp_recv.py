"""DWGC 体感摇杆 —— UDP 数据落盘工具 v0.4

监听 UDP 4210，把 16 字节定长报文按行写入 CSV，并给出收包率 / 丢包归因。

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
GAP_GUARD = 5000          # 超过这个跳变一律当乱序/重连，不计入丢包
RCVBUF_BYTES = 2 * 1024 * 1024

stats = {
    "total": 0, "lost": 0, "lost_zero_dt": 0, "lost_flow": 0,
    "reorder": 0, "hb": 0, "dup": 0, "last_mono": None,
}
stats_lock = threading.Lock()
stop_flag = threading.Event()


def writer_loop(path: str, q: "queue.Queue", t_start: float) -> None:
    """唯一写盘/打印线程：recv 循环永远不会因为磁盘或控制台阻塞。"""
    with open(path, "w", newline="", encoding="utf-8", buffering=1 << 20) as fh:
        w = csv.writer(fh)
        w.writerow(HEADER)
        last_flush = time.perf_counter()
        last_print = last_flush
        while not stop_flag.is_set() or not q.empty():
            try:
                item = q.get(timeout=0.2)
            except queue.Empty:
                item = None
            if item is not None:
                w.writerow(item)
            now = time.perf_counter()
            if now - last_flush >= 2.0:
                fh.flush()                  # 2 s 落一次盘，进程被杀最多丢 2 s
                last_flush = now
            if now - last_print >= 2.0:
                last_print = now
                with stats_lock:
                    s = dict(stats)
                tot = s["total"]
                lost = s["lost"]
                silent = 0.0 if s["last_mono"] is None else (now - s["last_mono"])
                print(
                    "收 %d 包  丢 %d 包  丢包率 %.2f%%  | 同毫秒丢 %d  真断流丢 %d"
                    "  | ack %d  乱序 %d  重复 %d  静默 %.1fs  运行 %.0fs"
                    % (tot, lost, 100.0 * lost / max(tot + lost, 1),
                       s["lost_zero_dt"], s["lost_flow"],
                       s["hb"], s["reorder"], s["dup"], silent, now - t_start),
                    flush=True,
                )


def main() -> None:
    out = sys.argv[1] if len(sys.argv) > 1 else "udp_log.csv"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 4210

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, RCVBUF_BYTES)
        real_buf = sock.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
    except OSError:
        real_buf = 0
    sock.bind(("0.0.0.0", port))
    sock.settimeout(0.5)

    print(f"监听 0.0.0.0:{port} -> {out}（接收缓冲 {real_buf // 1024} KB，Ctrl+C 结束）")

    q: "queue.Queue" = queue.Queue()
    t_start = time.perf_counter()
    th = threading.Thread(target=writer_loop, args=(out, q, t_start), daemon=True)
    th.start()

    last_seq = None
    last_mono = None
    try:
        while True:
            try:
                pkt, addr = sock.recvfrom(2048)
            except socket.timeout:
                continue
            if len(pkt) < 2:
                continue

            # 心跳：立刻回 ack，固件靠这个判 300 ms 级断线（M15）
            if pkt[0] == HB_MAGIC:
                try:
                    sock.sendto(ACK, addr)
                except OSError:
                    pass
                with stats_lock:
                    stats["hb"] += 1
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

            q.put((round(time.time() * 1000, 1), seq, x, y, x2, y2, trig, btn,
                   round(vbat / 10.0, 1), lost_total, round(mono * 1000, 3)))
    except KeyboardInterrupt:
        pass
    finally:
        stop_flag.set()
        th.join(timeout=5)
        try:
            sock.close()
        except OSError:
            pass
        print("\n已停止，数据已写入文件。")


if __name__ == "__main__":
    main()
