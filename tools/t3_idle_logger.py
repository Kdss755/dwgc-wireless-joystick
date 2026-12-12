import serial, time, sys, os

PORT = 'COM16'
OUT  = r'D:\DWGC\_t\serial_t3_idle_20261212.log'
TOTAL_S = 2400          # 最长记录 40 min，够 15 min 关机 + 唤醒
f = open(OUT, 'w', encoding='utf-8')

def log(s):
    f.write(s + '\n'); f.flush()

def stamp():
    return time.strftime('%H:%M:%S')

def open_port():
    s = serial.Serial()
    s.port = PORT; s.baudrate = 115200; s.timeout = 0.5
    s.dtr = False; s.rts = False
    s.open()
    time.sleep(0.3)
    s.dtr = True
    return s

s = None
try:
    s = open_port()
    log('#LOG %s opened' % stamp())
    time.sleep(0.3)
    s.write(b's')          # 待机开关：当前是关，按一次变开
    time.sleep(0.3)
    s.write(b'q')          # CSV 关，日志干净
    log('#LOG %s sent s + q, 开始静置计时' % stamp())
except Exception as e:
    log('#LOG open fail: %r' % (e,))
    sys.exit(1)

t0 = time.time()
lost_at = None
while time.time() - t0 < TOTAL_S:
    if s is None:
        try:
            s = open_port()
            log('#LOG %s port re-opened (wake?)' % stamp())
            lost_at = None
        except Exception:
            time.sleep(1.5)
            continue
    try:
        line = s.readline()
        if line:
            log('%s %s' % (stamp(), line.decode('utf-8', 'ignore').rstrip()))
    except Exception as e:
        log('#LOG %s port lost: %r (deep sleep?)' % (stamp(), e))
        try: s.close()
        except Exception: pass
        s = None
        lost_at = time.time()
        time.sleep(1.0)

log('#LOG %s end' % stamp())
try: s.close()
except Exception: pass
f.close()
