# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
t=[x for x in d.element.body.iter(qn('w:tbl')) if '方案类型' in ''.join(y.text or '' for y in x.iter(qn('w:t')))[:50]][0]
grid=t.find(qn('w:tblGrid'))
print('grid',[int(g.get(qn('w:w'))) for g in grid.findall(qn('w:gridCol'))])
for tr in t.findall(qn('w:tr')):
    cells=[''.join(y.text or '' for y in tc.iter(qn('w:t'))) for tc in tr.findall(qn('w:tc'))]
    print(len(cells),[c for c in cells])
