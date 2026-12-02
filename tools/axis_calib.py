# -*- coding: utf-8 -*-
"""四轴 + 扳机 的极值采集与标定值推算。

用法：python axis_calib.py [秒数] [输出csv]
运行后按提示依次把 左摇杆四方向、右摇杆四方向、扳机前后 各推到底并保持约 2 秒，
脚本只记录极值，不要求精确对齐时序。

输出：每通道 中心(mV) / 最小 / 最大 / 正负跨度，以及可直接填进 config.h 的建议值。
"""
import sys, time
import serial

PORT = 'COM11'
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 30.0
OUT = sys.argv[2] if len(sys.argv) > 2 else r'D:\DWGC\tools\calib_raw.csv'

import csv

s = serial.Serial(PORT, 115200, timeout=0.2)
s.reset_input_buffer()

print('开始采集 %.0f s。顺序：左摇杆 上/下/左/右 各推到底停 2 s，右摇杆同样，扳机 前推/回拉 各停 2 s。' % DUR)
t_end = time.time() + DUR
info, rows = [], []
while time.time() < t_end:
    line = s.readline().decode('utf-8', 'replace').strip()
    if not line:
        continue
    if line.startswith('#'):
        info.append(line)
    else:
        rows.append(line)
s.close()

with open(OUT, 'w', encoding='utf-8', newline='') as f:
    f.write('\n'.join(info) + '\n')
    w = csv.writer(f)
    w.writerow(['seq', 'lx_raw', 'lx_mv', 'ly_raw', 'ly_mv', 'rx_raw', 'rx_mv',
                'ry_raw', 'ry_mv', 't_raw', 't_mv', 'vb_raw', 'vb_mv', 'a', 'b', 'c', 'us'])
    for r in rows:
        w.writerow(r.split(','))

parsed = [r.split(',') for r in rows if len(r.split(',')) >= 17]
if not parsed:
    print('没抓到数据，检查串口占用（SSCOM / 串口监视器是否开着）。')
    sys.exit(1)

CH = {'lx_mv': 2, 'ly_mv': 4, 'rx_mv': 6, 'ry_mv': 8, 't_mv': 10, 'vb_mv': 12}

print('\n通道        最小  最大  极差  中位(极值均)')
res = {}
for name, idx in CH.items():
    v = [int(r[idx]) for r in parsed]
    lo, hi = min(v), max(v)
    mid = (lo + hi) // 2
    res[name] = (lo, hi, mid)
    print('%-10s %5d %5d %5d %5d' % (name, lo, hi, hi - lo, mid))

print('\n--- 建议填进 config.h ---')
print('TRIGGER_CENTER_MV   %d   // 扳机静止时的值（若采集时没动扳机，则取首 3 行均值）' % res['t_mv'][2])
print('TRIGGER_SPAN_MV     %d   // 前推满偏 − 中位' % (res['t_mv'][1] - res['t_mv'][2]))
print('TRIGGER_SPAN_NEG_MV %d   // 中位 − 回拉满偏' % (res['t_mv'][2] - res['t_mv'][0]))
print('JOY 左轴中心 %d / %d，右轴中心 %d / %d（仅作对照，实际由 c 键现场校准）'
      % (res['lx_mv'][2], res['ly_mv'][2], res['rx_mv'][2], res['ry_mv'][2]))
print('\n判断满偏是否合格：跨度应 > 1000 mV；若只有几十 mV，说明该轴没接或推杆没到极限。')
print('原始文件: %s' % OUT)
