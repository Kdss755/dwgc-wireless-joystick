# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
T=[x for x in d.element.body.iter(qn('w:tbl')) if '方案类型' in ''.join(y.text or '' for y in x.iter(qn('w:t')))[:50]][0]
W=[1250,2380,1600,1450]
grid=T.find(qn('w:tblGrid'))
for g in list(grid.findall(qn('w:gridCol'))): grid.remove(g)
for w in W: grid.append(grid.makeelement(qn('w:gridCol'),{qn('w:w'):str(w)}))
for tr in T.findall(qn('w:tr')):
    tcs=tr.findall(qn('w:tc'))
    print('cells',len(tcs))
    for tc,w in zip(tcs,W):
        tcPr=tc.find(qn('w:tcPr'))
        gs=tcPr.find(qn('w:gridSpan'))
        if gs is not None: tcPr.remove(gs)
        tcW=tcPr.find(qn('w:tcW'))
        tcW.set(qn('w:w'),str(w)); tcW.set(qn('w:type'),'dxa')
d.save(F); print('ok')
