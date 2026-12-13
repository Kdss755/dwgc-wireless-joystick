# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
for i,p in enumerate(d.element.body.iter(qn('w:p'))):
    t=''.join(x.text or '' for x in p.iter(qn('w:t')))
    if '2026年12月' in t or '刘' in t:
        print(i,repr(t[:60]))
