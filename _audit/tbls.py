# -*- coding: utf-8 -*-
import docx
from docx.table import Table
from docx.oxml.ns import qn
d=docx.Document(r"D:\DWGC\_backup\可行性报告_改体感加精简前_20261212.docx")
out=[]
out.append('d.tables 顶层表数: %d'%len(d.tables))
for i,t in enumerate(d.tables):
    out.append(f'  top{i}: {len(t.rows)}x{len(t.columns)} | ' + ' / '.join(c.text.strip()[:14] for c in t.rows[0].cells))
out.append('body 中所有 tbl 元素: %d'%len(d.element.body.findall('.//'+qn('w:tbl'))))
for i,el in enumerate(d.element.body.findall('.//'+qn('w:tbl'))):
    t=Table(el,d)
    try:
        head=' / '.join(c.text.strip()[:14] for c in t.rows[0].cells)
    except Exception as e:
        head='ERR'
    out.append(f'  all{i}: {len(t.rows)}x{len(t.columns)} | {head}')
open(r"D:\DWGC\_audit\tbls.txt","w",encoding="utf-8").write('\n'.join(out))
print('ok')
