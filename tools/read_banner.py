# -*- coding: utf-8 -*-
"""读自检固件的启动横幅（含芯片信息与 I2C 扫描），通过 DTR/RTS 复位后抓取。"""
import sys
import time
import serial

PORT = sys.argv[1] if len(sys.argv) > 1 else 'COM12'
s = serial.Serial(PORT, 115200, timeout=0.2)
# ESP32-S3 原生 USB CDC：拉 RTS 触发复位
s.rts = True
time.sleep(0.2)
s.rts = False
s.reset_input_buffer()
deadline = time.time() + 4
lines = []
while time.time() < deadline:
    ln = s.readline().decode('utf-8', 'replace').strip()
    if ln:
        lines.append(ln)
s.close()
print('\n'.join(lines) if lines else '（没有收到启动横幅，可能复位未生效，请按一下 RST 键后重跑）')
