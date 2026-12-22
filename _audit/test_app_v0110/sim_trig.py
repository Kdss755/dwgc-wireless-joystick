# DWGC App v0.1.10 扳机条回归用模拟设备（仅本机回环测试）：UDP 4210
#   0xA8→0xA9 参数应答；主动向最近一次请求来源推送 0xA5（50 Hz，trig 取自 trig_value.txt）+ 0xA6 心跳
#   用法：先启动本脚本，再把目标扳机值写入同目录 trig_value.txt（整数，可超 ±1000 以验证钳位）
import os
import socket
import struct
import time

HOST = '127.0.0.1'
UDP_PORT = 4210
HERE = os.path.dirname(os.path.abspath(__file__))
VAL_FILE = os.path.join(HERE, 'trig_value.txt')

profile, deadzone, mode, rail, fw_ver = 2, 73, 0, 3300, 956
raw = {11: 1650, 12: 1660, 13: 1670, 14: 1640, 15: 1700}
peer = None


def read_trig():
    try:
        with open(VAL_FILE, 'r', encoding='utf-8') as f:
            return max(-32768, min(32767, int(f.read().strip() or '0')))
    except Exception:
        return 0


def main():
    global profile, peer
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, UDP_PORT))
    s.settimeout(0.005)
    next_hb = 0.0
    next_frame = 0.0
    print('sim_trig on 4210', flush=True)
    while True:
        try:
            d, addr = s.recvfrom(2048)
        except (socket.timeout, ConnectionResetError, OSError):
            d, addr = b'', None
        if d:
            peer = addr
            if len(d) >= 8 and d[0] == 0xA8:
                seq, cmd, field = d[1], d[2], d[3]
                val = d[4] | (d[5] << 8)
                res, out = 0, val
                if cmd == 0:
                    if field == 1: out = deadzone
                    elif field == 2: out = mode
                    elif field == 3: out = rail
                    elif field == 4: out = profile
                    elif field == 6: out = fw_ver
                    elif field in raw: out = raw[field]
                    else: res = 1
                else:
                    if field == 4 and 1 <= val <= 4:
                        profile = val; out = val
                    elif field in (1, 2):
                        out = val
                    else:
                        res = 1
                s.sendto(struct.pack('<BBBBHHBB', 0xA9, seq, field, out & 0xFF, (out >> 8) & 0xFF, res, 0, 0), addr)
        now = time.time()
        if peer is not None and now >= next_frame:
            tr = read_trig()
            frame = struct.pack('<BBBBhhhhhBB', 0xA5, 0, 0, 0, 640, 320, -420, 260, tr, 0x05, 0)
            s.sendto(frame, peer)
            next_frame = now + 0.02
            if now >= next_hb:
                hb = struct.pack('<BBBBBBBBHBBBBBB', 0xA6, 0, 0, 0, 0, 0, 0, 0, rail, 0, mode, 0, 0, 0, 0)
                s.sendto(hb, peer)
                next_hb = now + 0.5


if __name__ == '__main__':
    main()