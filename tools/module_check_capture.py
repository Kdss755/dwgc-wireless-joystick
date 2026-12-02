# -*- coding: utf-8 -*-
"""抓取 ModuleCheck（四轴版）串口输出并做静态统计。

用法：python module_check_capture.py [秒数] [输出csv]
"""
import sys, time, statistics
import serial

PORT = sys.argv[3] if len(sys.argv) > 3 else 'COM11'
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
OUT = sys.argv[2] if len(sys.argv) > 2 else r'D:\DWGC\tools\module_wired.csv'

COLS = ['seq', 'lx_raw', 'lx_mv', 'ly_raw', 'ly_mv', 'rx_raw', 'rx_mv',
        'ry_raw', 'ry_mv', 't_raw', 't_mv', 'vb_raw', 'vb_mv', 'a', 'b', 'c', 'us']

s = serial.Serial(PORT, 115200, timeout=0.2)
s.reset_input_buffer()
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

with open(OUT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(info) + '\n')
    f.write(','.join(COLS) + '\n')
    f.write('\n'.join(rows) + '\n')

print('--- 一次性信息 ---')
for i in info:
    print(i)
print('--- 采样 ---')
print('行数: %d, 时长 %.1f s, 速率 %.1f Hz' % (len(rows), DUR, len(rows) / DUR))

parsed = []
for r in rows:
    f = r.split(',')
    if len(f) >= len(COLS):
        parsed.append(f)

def stat(idx, name):
    v = [int(r[idx]) for r in parsed]
    if not v:
        print('%s: 无数据' % name)
        return
    print('%s: 均值 %d, 最小 %d, 最大 %d, 极差 %d, 标准差 %.1f'
          % (name, statistics.mean(v), min(v), max(v), max(v) - min(v),
             statistics.pstdev(v)))

CH = [(2, '左摇杆 X mV'), (4, '左摇杆 Y mV'), (6, '右摇杆 X mV'),
      (8, '右摇杆 Y mV'), (10, '扳机 mV'), (12, '电量 mV')]
for i, n in CH:
    stat(i, n)

for i, n in [(13, 'A'), (14, 'B'), (15, 'C')]:
    v = [r[i] for r in parsed]
    print('按键%s 电平分布: 高 %d / 低 %d' % (n, v.count('1'), v.count('0')))
print('原始文件: %s' % OUT)
