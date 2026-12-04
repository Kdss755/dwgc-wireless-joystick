# -*- coding: utf-8 -*-
"""打印方案书表1（33 项指标）的 M20—M30 行，用于定位要删/要改的指标。"""
import io
import sys
import docx

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

DOC = r'd:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx'
d = docx.Document(DOC)
t = d.tables[0]
for ri, r in enumerate(t.rows):
    cells = [c.text.strip().replace('\n', ' ') for c in r.cells]
    tag = cells[0]
    if tag.startswith('M') and tag[1:].isdigit() and 18 <= int(tag[1:]) <= 30:
        print('ROW %d' % ri)
        for ci, v in enumerate(cells):
            print('   c%d: %s' % (ci, v))
