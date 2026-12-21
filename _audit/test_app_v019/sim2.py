# DWGC App v0.1.9 UI 联调模拟设备（仅本机回环测试）：UDP 4210
#   0xA8→0xA9 参数应答；主动向最近一次请求来源推送 0xA5 实时轴值（50 Hz）+ 0xA6 心跳
import socket, struct, threading, time, math, sys

HOST = '127.0.0.1'
UDP_PORT = 4210
profile = 2
deadzone = 75
mode = 0
rail = 3300
fw_ver = 955
raw = {11: 1650, 12: 1660, 13: 1670, 14: 1640, 15: 1700}
peer = {'addr': None}
pose = {'live': True}

def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)

def telemetry_loop(stop):
    global profile
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, UDP_PORT))
    s.settimeout(0.05)
    t0 = time.time()
    next_hb = 0.0
    while not stop.is_set():
        try:
            d, addr = s.recvfrom(2048)
        except (socket.timeout, ConnectionResetError, OSError):
            d, addr = b'', None
        if d:
            peer['addr'] = addr
            if len(d) >= 2:
                m = d[0]
                if m == 0xA8 and len(d) >= 8:
                    seq, cmd, field = d[1], d[2], d[3]
                    val = d[4] | (d[5] << 8)
                    res = 0
                    out = val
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
                    rsp = struct.pack('<BBBBHHBB', 0xA9, seq, field, out & 0xFF, (out >> 8) & 0xFF, res, 0, 0)
                    s.sendto(rsp, addr)
        now = time.time()
        a = peer['addr']
        if a is not None:
            t = now - t0
            if pose['live']:
                x  = int(640 * math.sin(t * 1.9))
                y  = int(420 * math.sin(t * 1.3 + 0.8))
                x2 = int(520 * math.sin(t * 1.1 + 2.2))
                y2 = int(380 * math.sin(t * 2.3 + 0.3))
                tr = int(600 * math.sin(t * 0.9))
            else:
                x, y, x2, y2, tr = 600, 320, -420, 260, 450
            frame = struct.pack('<BBBBhhhhhBB', 0xA5, 0, 0, 0, x, y, x2, y2, tr, 0x05, 0)
            s.sendto(frame, a)
            if now >= next_hb:
                hb = struct.pack('<BBBBBBBBHBBBBBB', 0xA6, 0, 0, 0, 0, 0, 0, 0, rail, 0, mode, 0, 0, 0, 0)
                s.sendto(hb, a)
                next_hb = now + 0.5
        time.sleep(0.02)

def main():
    stop = threading.Event()
    threading.Thread(target=telemetry_loop, args=(stop,), daemon=True).start()
    log('sim v019 on 4210')
    try:
        while True:
            time.sleep(1)
            if '--still' in sys.argv:
                pose['live'] = False
    except KeyboardInterrupt:
        stop.set()

if __name__ == '__main__':
    main()