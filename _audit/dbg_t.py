# -*- coding: utf-8 -*-
import docx
from docx.table import Table
from docx.oxml.ns import qn
d=docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx")
T=[Table(el,d) for el in d.element.body.findall('.//'+qn('w:tbl'))]
t=next(x for x in T if x.rows[0].cells[0].text.strip()=='任务书条款')
print('rows',len(t.rows))
for i,r in enumerate(t.rows):
    print(i, r._tr.getparent().tag, [c.text.strip()[:8] for c in r.cells])
