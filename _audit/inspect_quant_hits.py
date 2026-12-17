# -*- coding: utf-8 -*-
import docx, re
F = r'D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx'
d = docx.Document(F)
keys = ['GPIO16','GPIO17','3 点均值','α≈0.7','120 mV','3.6%','20 B','−474','+526','M8','M6','M1 ','心跳帧','默认 5%','固件当前','≤7 ms','±0.2','±0.8','20 B 心跳','实机']
def cell_text(c):
    return ' '.join(c.text.split())
print('--- paragraphs ---')
for i,p in enumerate(d.paragraphs):
    t=' '.join(p.text.split())
    if any(k in t for k in keys):
        print(i, repr(t[:400]))
print('--- tables ---')
for ti,tb in enumerate(d.tables):
    for ri,row in enumerate(tb.rows):
        seen=set()
        for ci,c in enumerate(row.cells):
            if id(c._tc) in seen: continue
            seen.add(id(c._tc))
            t=cell_text(c)
            if any(k in t for k in keys):
                print(f'T{ti} R{ri} C{ci}: {t[:600]}')