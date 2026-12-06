"""只监听串口，绝不复位板子。

`read_banner.py` 会拉 RTS 触发复位再抓启动横幅；
本脚本相反，显式把 DTR / RTS 都保持释放，只被动读，
用来确认板子里正在跑的固件是否还活着（例如 WifiCheck 的 "# alive" 心跳）。

区别很重要：板子正在稳定运行时，任何一次误拉 RTS 都会把现场清掉。

用法：
    python tools/alive_watch.py [COM口] [监听秒数]
    python tools/alive_watch.py COM11 6
"""

import sys
import time

import serial

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM11"
SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 6.0

s = serial.Serial(PORT, 115200, timeout=0.3)
s.dtr = False   # DTR 接 GPIO0：保持释放，避免进下载模式
s.rts = False   # RTS 接 EN：保持释放，避免复位
s.reset_input_buffer()

t0 = time.time()
got = 0
while time.time() - t0 < SECS:
    line = s.readline()
    if not line:
        continue
    print(line.decode("utf-8", "replace").rstrip())
    got += 1
s.close()
print(f"--- got {got} lines in {SECS:.0f}s ---")
