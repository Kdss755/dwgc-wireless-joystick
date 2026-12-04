# -*- coding: utf-8 -*-
"""打印方案书表1 的 M13—M17 与 M28 行，核对断线判定/重连/休眠阈值的原文口径。"""
import io
import sys
import docx

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

DOC = r'd:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx'
d = docx.Document(DOC)
t = d.tables[0]
WANT = {13, 14, 15, 16, 17, 28}
for ri, r in enumerate(t.rows):
    cells = [c.text.strip().replace('\n', ' ') for c in r.cells]
    tag = cells[0]
    if tag.startswith('M') and tag[1:].isdigit() and int(tag[1:]) in WANT:
        print('ROW %d' % ri)
        for ci, v in enumerate(cells):
            print('   c%d: %s' % (ci, v))
