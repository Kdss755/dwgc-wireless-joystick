# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
t=[x for x in d.element.body.iter(qn('w:tbl')) if '任务书底线' in ''.join(y.text or '' for y in x.iter(qn('w:t')))[:120]][0]
for i,tr in enumerate(t.findall(qn('w:tr'))):
    cells=[''.join(y.text or '' for y in tc.iter(qn('w:t'))) for tc in tr.findall(qn('w:tc'))]
    print(i, len(cells))
    for c in cells: print('   ',repr(c))
