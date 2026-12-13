# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
F = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
items=[]
def walk(c):
    for ch in c.iterchildren():
        t=ch.tag.split('}')[-1]
        if t=='p': items.append(Paragraph(ch,d))
        elif t=='tbl':
            for r in Table(ch,d).rows:
                for cc in r.cells: walk(cc._tc)
walk(d.element.body)
p=next(x for x in items if x.text.startswith('预算是本次可行性判断'))
for i in (16,17,18):
    r=p.runs[i]; rf=r._element.find(qn('w:rPr'))
    print(i,repr(r.text), rf.xml if rf is not None else None)
