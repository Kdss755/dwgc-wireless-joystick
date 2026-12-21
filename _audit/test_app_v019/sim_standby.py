# 复现「固件 30 s 无操作待机 + 仅剩 1 Hz 参数轮询应答」场景的模拟设备：
#   0-8 s   正常：0xA5 100 Hz + 0xA6 10 Hz（等同固件真实发送速率）
#   8 s 起  待机：停发 0xA5/0xA6，只应答 0xA8 轮询（每 1 s 一次），并按 DROP 概率丢应答
# 用于验证 App 侧 1.2 s 看门狗在只有 1 Hz 轮询应答时是否会红绿闪。
import socket, struct, threading, time, math, sys

HOST = '127.0.0.1'
UDP_PORT = 4210
DROP = float(sys.argv[1]) if len(sys.argv) > 1 else 0.25   # 待机后参数应答丢失概率
TELEMETRY_SECS = 8.0
profile, deadzone, mode, rail, fw_ver = 2, 75, 0, 3300, 955
peer = {'addr': None}

import random
random.seed(7)

def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, UDP_PORT))
    s.settimeout(0.0)
    t0 = time.time()
    t_start = t0
    dropped = {'poll': 0, 'sent': 0}
    next_send = t0
    next_hb = t0
    print('sim_standby on 4210 (telemetry %.0fs then standby)' % TELEMETRY_SECS, flush=True)
    while True:
        now = time.time()
        # 收包（非阻塞）
        while True:
            try:
                d, addr = s.recvfrom(2048)
            except (BlockingIOError, ConnectionResetError, OSError):
                break
            if d:
                peer['addr'] = addr
                if len(d) >= 8 and d[0] == 0xA8:
                    in_standby = (now - t_start) >= TELEMETRY_SECS
                    if in_standby and random.random() < DROP:
                        dropped['poll'] += 1
                        continue
                    seq, cmd, field = d[1], d[2], d[3]
                    val = d[4] | (d[5] << 8)
                    res, out = 0, val
                    if cmd == 0:
                        if field == 1: out = deadzone
                        elif field == 2: out = mode
                        elif field == 3: out = rail
                        elif field == 4: out = profile
                        elif field == 6: out = fw_ver
                        elif field in (11, 12, 13, 14, 15): out = 1650
                        else: res = 1
                    else:
                        if field in (1, 2, 4): out = val
                        else: res = 1
                    rsp = struct.pack('<BBBBHHBB', 0xA9, seq, field, out & 0xFF, (out >> 8) & 0xFF, res, 0, 0)
                    s.sendto(rsp, addr)
                    dropped['sent'] += 1
        a = peer['addr']
        elapsed = now - t_start
        if a is not None and elapsed < TELEMETRY_SECS:
            t = now - t0
            x  = int(640 * math.sin(t * 1.9)); y  = int(420 * math.sin(t * 1.3 + 0.8))
            x2 = int(520 * math.sin(t * 1.1 + 2.2)); y2 = int(380 * math.sin(t * 2.3 + 0.3))
            tr = int(600 * math.sin(t * 0.9))
            frame = struct.pack('<BBBBhhhhhBB', 0xA5, 0, 0, 0, x, y, x2, y2, tr, 0x05, 0)
            if now >= next_send:
                s.sendto(frame, a); next_send = now + 0.01
            if now >= next_hb:
                hb = struct.pack('<BBBBBBBBHBBBBBB', 0xA6, 0, 0, 0, 0, 0, 0, 0, rail, 0, mode, 0, 0, 0, 0)
                s.sendto(hb, a); next_hb = now + 0.1
        elif a is not None and elapsed >= TELEMETRY_SECS and int(elapsed) % 5 == 0 and now >= next_hb:
            next_hb = now + 5.0
            print('standby t=%.0fs  A9 sent=%d dropped=%d' % (elapsed, dropped['sent'], dropped['poll']), flush=True)
        time.sleep(0.002)

if __name__ == '__main__':
    main()