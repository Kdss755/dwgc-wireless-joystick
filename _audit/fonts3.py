# -*- coding: utf-8 -*-
import docx
from collections import Counter
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
c=Counter()
for r in d.element.body.iter(qn('w:r')):
    rPr=r.find(qn('w:rPr'))
    if rPr is None: continue
    rf=rPr.find(qn('w:rFonts'))
    if rf is None: continue
    c[(rf.get(qn('w:ascii')), rf.get(qn('w:eastAsia')))]+=1
print(c.most_common(6))
