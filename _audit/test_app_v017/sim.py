# DWGC App v0.1.7 本机联调用模拟设备：UDP 4210（0xA8/A9、0xAB/AC）+ HTTP :80（/api/ota multipart）
import socket, struct, threading, json, zlib, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HOST = '127.0.0.1'
UDP_PORT = 4210
BLOBS = {}
for i in range(1, 4):
    # 92 字节：第 1 字节作为槽号标记，便于核对恢复写回内容；p4 故意留空槽
    BLOBS[i] = bytes([i]) + bytes((i * 17 + k) % 251 for k in range(91))
profile = 2
raw = {11: 1650, 12: 1660, 13: 1670, 14: 1640, 15: 1700}
put_seen = {}
cal_cmds = []

def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)

def udp_loop(stop):
    global profile
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, UDP_PORT))
    s.settimeout(0.3)
    log('udp listen 4210')
    while not stop.is_set():
        try:
            d, addr = s.recvfrom(2048)
        except socket.timeout:
            continue
        if len(d) < 2:
            continue
        m = d[0]
        if m == 0xA8 and len(d) >= 8:
            seq, cmd, field = d[1], d[2], d[3]
            val = d[4] | (d[5] << 8)
            res = 0
            out = val
            if cmd == 0:
                if field == 1: out = 90
                elif field == 2: out = 0
                elif field == 3: out = 3300
                elif field == 4: out = profile
                elif field == 6: out = 950
                elif field in raw: out = raw[field]
                else: res = 1
            else:
                if field == 10:
                    cal_cmds.append(val)
                    log('CAL cmd', val)
                    out = val
                    res = 0
                elif field == 4:
                    if 1 <= val <= 4:
                        profile = val
                        out = val
                    else:
                        res = 2
                elif field in (1, 2):
                    out = val
                else:
                    res = 1
            rsp = struct.pack('<BBBBHHBB', 0xA9, seq, field, out & 0xFF, (out >> 8) & 0xFF, res, 0, 0)
            s.sendto(rsp, addr)
        elif m == 0xAB and len(d) >= 5:
            seq, op, slot, ln = d[1], d[2], d[3], d[4]
            if slot < 1 or slot > 4:
                rsp = struct.pack('<BBBBBB', 0xAC, seq, op, slot, 5, 0)
            elif op == 1:
                if slot in BLOBS:
                    b = BLOBS[slot]
                    rsp = struct.pack('<BBBBBB', 0xAC, seq, op, slot, 0, len(b)) + b
                else:
                    rsp = struct.pack('<BBBBBB', 0xAC, seq, op, slot, 3, 0)
                log('CFG GET', slot)
            elif op == 2:
                b = d[5:5 + ln]
                if len(b) == 92:
                    put_seen[slot] = b
                    ok = (slot in BLOBS and b == BLOBS[slot])
                    log('CFG PUT', slot, 'match_export=', ok)
                    rsp = struct.pack('<BBBBBB', 0xAC, seq, op, slot, 0 if ok else 9, 0)
                else:
                    rsp = struct.pack('<BBBBBB', 0xAC, seq, op, slot, 1, 0)
            else:
                rsp = struct.pack('<BBBBBB', 0xAC, seq, op, slot, 1, 0)
            s.sendto(rsp, addr)

class H(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        log('HTTP', fmt % args)
    def do_POST(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        ln = int(self.headers.get('Content-Length', '0'))
        body = self.rfile.read(ln)
        ctype = self.headers.get('Content-Type', '')
        boundary = None
        for part in ctype.split(';'):
            part = part.strip()
            if part.startswith('boundary='):
                boundary = part.split('=', 1)[1].strip('"').encode()
        fw = b''
        if boundary:
            sep = b'--' + boundary
            idx = body.find(b'\r\n\r\n')
            if idx >= 0:
                start = idx + 4
                end = body.find(b'\r\n' + sep, start)
                if end >= 0:
                    fw = body[start:end]
        size = int(q.get('size', ['0'])[0])
        crc = int(q.get('crc32', ['0'])[0])
        got_crc = zlib.crc32(fw) & 0xFFFFFFFF
        ok = (len(fw) == size and got_crc == crc)
        log('OTA POST path=%s size=%d got=%d crc_want=%d crc_got=%d ok=%s' % (u.path, size, len(fw), crc, got_crc, ok))
        if u.path == '/api/ota' and ok:
            resp = json.dumps({'ok': True, 'version': 'v0.9.50', 'state': 'ok, rebooting', 'got': len(fw), 'size': size, 'crc32': got_crc}).encode()
            self.send_response(200)
        else:
            resp = json.dumps({'ok': False, 'version': 'v0.9.50', 'state': 'crc mismatch' if len(fw) == size else 'size/generic error', 'got': len(fw), 'size': size, 'crc32': got_crc}).encode()
            self.send_response(400)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(resp)))
        self.end_headers()
        self.wfile.write(resp)

def main():
    stop = threading.Event()
    t = threading.Thread(target=udp_loop, args=(stop,), daemon=True)
    t.start()
    try:
        srv = ThreadingHTTPServer((HOST, 80), H)
    except Exception as e:
        log('HTTP bind 80 failed:', repr(e))
        sys.exit(3)
    log('http listen 80')
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()