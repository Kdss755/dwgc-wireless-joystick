# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
for p in d.element.body.iter(qn('w:p')):
    for r in p.iter(qn('w:r')):
        rPr=r.find(qn('w:rPr'))
        if rPr is None: continue
        rf=rPr.find(qn('w:rFonts'))
        if rf is None: continue
        if rf.get(qn('w:ascii'))=='楷体_GB2312':
            t=''.join(x.text or '' for x in r.iter(qn('w:t')))
            print(repr(t), '| 段:', repr(''.join(x.text or '' for x in p.iter(qn('w:t')))[:40]))
