# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
ps=list(d.element.body.iter(qn('w:p')))
for r in ps[16].iter(qn('w:r')):
    for x in r.iter(qn('w:t')):
        if x.text=='7': x.text='13'
print('封面日期已改为', ''.join(x.text or '' for x in ps[16].iter(qn('w:t'))))
d.save(F)
