# -*- coding: utf-8 -*-
"""抓 6 秒 I2C 扫描结果。"""
import sys
import time
import serial

PORT = sys.argv[1] if len(sys.argv) > 1 else 'COM12'
s = serial.Serial(PORT, 115200, timeout=0.5)
got = []
deadline = time.time() + 6
while time.time() < deadline:
    ln = s.readline().decode('utf-8', 'replace').strip()
    if ln:
        got.append(ln)
s.close()
print('\n'.join(got[-8:]) if got else '（无输出）')
