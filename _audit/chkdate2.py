# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
ps=list(d.element.body.iter(qn('w:p')))
for r in ps[16].iter(qn('w:r')):
    print(repr(''.join(x.text or '' for x in r.iter(qn('w:t')))))
