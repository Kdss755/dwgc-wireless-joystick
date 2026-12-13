# -*- coding: utf-8 -*-
import docx
from docx.table import Table
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
t=next(x for x in [Table(el,d) for el in d.element.body.findall('.//'+qn('w:tbl'))] if x.rows[0].cells[0].text.strip()=='任务书条款')
n=0
for r in t.rows:
    ex=r._tr.find(qn('w:tblPrEx'))
    if ex is not None:
        r._tr.remove(ex); n+=1
print('去掉 tblPrEx 行数:', n)
hdr=t.rows[0]._tr
trPr=hdr.find(qn('w:trPr'))
if trPr is None:
    trPr=hdr.makeelement(qn('w:trPr'),{})
    hdr.insert(0,trPr)
for ch in list(trPr):
    trPr.remove(ch)
trPr.append(trPr.makeelement(qn('w:tblHeader'),{}))
trPr.append(trPr.makeelement(qn('w:cantSplit'),{}))
d.save(F)
print('ok')
