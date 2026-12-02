"""DWGC 体感摇杆 —— 串口转 UDP 桥 v0.2（16 字节四轴报文）

Qt 6.10.3 这套安装里没有 Qt SerialPort 模块，所以上位机不走串口，
改由本脚本把串口 CSV 转成上位机能吃的 16 字节 UDP 报文。

串口 CSV 口径（固件 v0.5，与 config.h 一致）：
  # t_us,x,y,x2,y2,trig,btn,vbat,seq     —— 9 列，首列为时间戳
兼容旧的 4 列 CSV（seq,x,y,trig）与 6 列 CSV（多 btn/vbat），列数不足时补 0。

用法：
  python serial_bridge.py --port COM11
  python serial_bridge.py --file ..\\..\\host\\DWGC_Host\\build\\demo.csv
"""
import argparse
import socket
import struct
import sys
import time

MAGIC = 0xA5
DEV_ID = 1
FMT = "<BBHhhhhhBB"        # magic id seq x y x2 y2 trig buttons vbat
assert struct.calcsize(FMT) == 16


def pack(seq, x, y, x2, y2, trig, buttons=0, vbat=50) -> bytes:
    def clamp(v, lo, hi):
        return max(lo, min(hi, int(v)))
    return struct.pack(
        FMT, MAGIC, DEV_ID, seq & 0xFFFF,
        clamp(x, -32768, 32767), clamp(y, -32768, 32767),
        clamp(x2, -32768, 32767), clamp(y2, -32768, 32767),
        clamp(trig, -32768, 32767), clamp(buttons, 0, 255), clamp(vbat, 0, 255),
    )


def parse_line(line: str):
    """返回 (x, y, x2, y2, trig, buttons, vbat) 或 None。"""
    line = line.strip()
    if not line or line.startswith("#") or line.startswith("seq"):
        return None
    parts = [p for p in line.split(",")]
    if len(parts) < 4:
        return None
    try:
        if len(parts) >= 9:          # 固件 v0.5：t_us,x,y,x2,y2,trig,btn,vbat,seq
            return (int(parts[1]), int(parts[2]), int(parts[3]), int(parts[4]),
                    int(parts[5]), int(parts[6]), int(parts[7]))
        if len(parts) >= 6:          # 旧 6 列：seq,x,y,trig,btn,vbat
            return (int(parts[1]), int(parts[2]), 0, 0, int(parts[3]),
                    int(parts[4]), int(parts[5]))
        return (int(parts[1]), int(parts[2]), 0, 0, int(parts[3]), 0, 50)
    except ValueError:
        return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", help="串口名，如 COM11")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--file", help="用 CSV 文件模拟串口（自检用）")
    ap.add_argument("--dst", default="127.0.0.1")
    ap.add_argument("--udp", type=int, default=4210)
    ap.add_argument("--hz", type=float, default=50.0, help="回放速率")
    args = ap.parse_args()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    seq = 0
    sent = 0
    t0 = time.time()

    if args.file:
        with open(args.file, encoding="utf-8") as fh:
            period = 1.0 / max(args.hz, 1.0)
            for line in fh:
                rec = parse_line(line)
                if rec is None:
                    continue
                sock.sendto(pack(seq, *rec), (args.dst, args.udp))
                seq += 1
                sent += 1
                time.sleep(period)
                if sent % 50 == 0:
                    print(f"已转发 {sent} 包 -> {args.dst}:{args.udp}", flush=True)
        print(f"回放结束，共 {sent} 包，用时 {time.time() - t0:.1f}s")
        return

    if not args.port:
        ap.error("要么给 --port，要么给 --file")

    try:
        import serial
    except ImportError:
        sys.exit("缺少 pyserial：pip install pyserial -i https://pypi.tuna.tsinghua.edu.cn/simple")

    with serial.Serial(args.port, args.baud, timeout=1) as sp:
        print(f"{args.port} @{args.baud} -> UDP {args.dst}:{args.udp}（Ctrl+C 结束）", flush=True)
        while True:
            raw = sp.readline().decode("utf-8", "ignore")
            rec = parse_line(raw)
            if rec is None:
                continue
            sock.sendto(pack(seq, *rec), (args.dst, args.udp))
            seq += 1
            sent += 1
            if sent % 50 == 0:
                print(f"已转发 {sent} 包", flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n已停止。")
