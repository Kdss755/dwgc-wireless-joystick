import time
import serial

port = "COM13"
try:
    s = serial.Serial(port, 1200, timeout=0.2)
    s.dtr = False
    s.rts = True
    time.sleep(0.1)
    s.rts = False
    time.sleep(0.1)
    s.close()
    print("1200bps touch sent")
except Exception as e:
    print("touch failed:", e)

time.sleep(2.5)

import serial.tools.list_ports as lp
for p in lp.comports():
    print(p.device, "|", p.description, "|", p.hwid)
