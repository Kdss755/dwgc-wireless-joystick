# -*- coding: utf-8 -*-
import docx
from collections import Counter
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
c=Counter()
for p in d.element.body.iter(qn('w:p')):
    for r in p.iter(qn('w:r')):
        rPr=r.find(qn('w:rPr'))
        f=None
        if rPr is not None:
            rf=rPr.find(qn('w:rFonts'))
            if rf is not None: f=rf.get(qn('w:eastAsia'))
        if f: c[f]+=1
print(c.most_common())
