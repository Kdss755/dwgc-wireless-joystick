"""DWGC 体感摇杆 —— UDP 数据落盘工具 v0.3

监听 UDP 4210，把 16 字节定长报文按行写入 CSV，并在控制台按秒打印
收包率 / 丢包率 / 序号跳变。CSV 可直接给 latency_stats.py 出图。

报文布局（小端 packed，PACKET_VERSION 2）：
magic(u8) id(u8) seq(u16) x(i16) y(i16) x2(i16) y2(i16) trig(i16) buttons(u8) vbat(u8)
x/y = 左摇杆，x2/y2 = 右摇杆，均为 ±2000；trig 为 ±1000，中位 0。

v0.3 起本工具也回 ack：收到心跳（magic 0xA6）就回 2 字节 {0xA7,0x01}。
固件靠这个 300 ms 级的 ack 判为断线（方案书 M15）。不回 ack 的老工具仍能用，
固件会自动退回「无客户端 + 3 s」的兜底判据，只是达不到 M15 的口径。

用法：python udp_recv.py [输出文件] [监听端口]
"""
import csv
import socket
import struct
import sys
import time

MAGIC = 0xA5
HB_MAGIC = 0xA6
ACK_MAGIC = 0xA7
ACK = bytes([ACK_MAGIC, 0x01])
FMT = "<BBHhhhhhBB"        # magic id seq x y x2 y2 trig buttons vbat
SIZE = struct.calcsize(FMT)
assert SIZE == 16, "报文必须 16 字节，与固件 PACKET_SIZE 一致"
HB_FMT = "<BBHIHBBBBBB"    # 心跳：magic id seq uptime rail_mv bat_low mode clients drift flags rsv
assert struct.calcsize(HB_FMT) == 16, "心跳必须 16 字节，与固件 HB_SIZE 一致"


def main() -> None:
    out = sys.argv[1] if len(sys.argv) > 1 else "udp_log.csv"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 4210

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", port))
    sock.settimeout(1.0)

    print(f"监听 0.0.0.0:{port} -> {out}（Ctrl+C 结束）")

    total, lost, last_seq, last_t = 0, 0, None, time.time()
    hb_n, hb_last_t = 0, 0.0
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["t_ms", "seq", "x", "y", "x2", "y2", "trig", "buttons", "vbat", "lost"])

        while True:
            try:
                pkt, addr = sock.recvfrom(64)
            except socket.timeout:
                continue
            if len(pkt) < 2:
                continue

            # 心跳：立刻回 ack，让固件能判 300 ms 级断线（M15）
            if pkt[0] == HB_MAGIC:
                try:
                    sock.sendto(ACK, addr)
                except OSError:
                    pass
                hb_n += 1
                hb_last_t = time.time()
                continue

            if len(pkt) < SIZE:
                continue
            magic, dev, seq, x, y, x2, y2, trig, btn, vbat = struct.unpack(FMT, pkt[:SIZE])
            if magic != MAGIC:
                continue

            if last_seq is not None:
                gap = (seq - last_seq) & 0xFFFF
                if gap > 1:
                    lost += gap - 1
            last_seq = seq
            total += 1

            w.writerow([round(time.time() * 1000, 1), seq, x, y, x2, y2, trig, btn,
                        round(vbat / 10.0, 1), lost])

            now = time.time()
            if now - last_t >= 1.0:
                fh.flush()          # 每秒落盘一次，进程被强制结束时最多丢 1 秒
                hb_rate = "心跳停" if (not hb_last_t or now - hb_last_t > 0.5) else "心跳正常"
                print(f"收 {total} 包  丢 {lost} 包  丢包率 {lost / max(total + lost, 1):.2%}"
                      f"  ack 已回 {hb_n}  {hb_rate}",
                      flush=True)
                last_t = now


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n已停止，数据已写入文件。")
