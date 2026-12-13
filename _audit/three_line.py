# -*- coding: utf-8 -*-
import docx
from docx.table import Table
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
T=[Table(el,d) for el in d.element.body.findall('.//'+qn('w:tbl'))]
t=next(x for x in T if x.rows[0].cells[0].text.strip()=='任务书条款')
tbl=t._tbl
# 去掉所有行级 tblPrEx
for r in t.rows:
    ex=r._tr.find(qn('w:tblPrEx'))
    if ex is not None: r._tr.remove(ex)
# 表级三线表边框
pr=tbl.tblPr
old=pr.find(qn('w:tblBorders'))
if old is not None: pr.remove(old)
bd=pr.makeelement(qn('w:tblBorders'),{})
def line(tag,val,sz):
    e=bd.makeelement(qn(tag),{})
    if val=='nil':
        e.set(qn('w:val'),'nil')
    else:
        e.set(qn('w:val'),'single'); e.set(qn('w:sz'),str(sz)); e.set(qn('w:space'),'0'); e.set(qn('w:color'),'000000')
    bd.append(e)
line('w:top','single',12)
line('w:left','nil',0)
line('w:bottom','single',12)
line('w:right','nil',0)
line('w:insideH','nil',0)
line('w:insideV','nil',0)
pr.append(bd)
# 清掉单元格级边框
for r in t.rows:
    for c in r.cells:
        tcPr=c._tc.find(qn('w:tcPr'))
        if tcPr is not None:
            b=tcPr.find(qn('w:tcBorders'))
            if b is not None: tcPr.remove(b)
# 表头行下框线 0.75 磅
def setb(cell, sz):
    tcPr=cell._tc.get_or_add_tcPr()
    bd2=tcPr.makeelement(qn('w:tcBorders'),{})
    e=bd2.makeelement(qn('w:bottom'),{})
    e.set(qn('w:val'),'single'); e.set(qn('w:sz'),str(sz)); e.set(qn('w:space'),'0'); e.set(qn('w:color'),'000000')
    bd2.append(e)
    tcPr.append(bd2)
for c in t.rows[0].cells: setb(c,6)
d.save(F)
print('ok')
