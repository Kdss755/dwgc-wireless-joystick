# -*- coding: utf-8 -*-
import docx
from docx.table import Table
from docx.text.paragraph import Paragraph
F = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F); items=[]
def walk(c):
    for ch in c.iterchildren():
        t=ch.tag.split('}')[-1]
        if t=='p': items.append(Paragraph(ch,d))
        elif t=='tbl':
            for r in Table(ch,d).rows:
                for cc in r.cells: walk(cc._tc)
walk(d.element.body)
for x in items:
    if '图2.3' in x.text and '数据处理流程' in x.text:
        print(repr(x.text)); print([r.text for r in x.runs])
