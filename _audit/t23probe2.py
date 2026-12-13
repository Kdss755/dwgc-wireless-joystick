# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
tbls=list(d.element.body.iter(qn('w:tbl')))
print('tbl count',len(tbls))
for i,t in enumerate(tbls):
    txt=''.join(x.text or '' for x in t.iter(qn('w:t')))
    print(i, len(txt), repr(txt[:40]))
    if '任务书底线' in txt[:120]:
        grid=t.find(qn('w:tblGrid'))
        ws=[int(g.get(qn('w:w'))) for g in grid.findall(qn('w:gridCol'))]
        print('  grid twips',ws,'=',round(sum(ws)/567*2.54,2),'cm')
        for r in t.findall(qn('w:tr'))[:2]:
            for tc in r.findall(qn('w:tc')):
                p=tc.find(qn('w:p')); pPr=p.find(qn('w:pPr'))
                print('  pPr:', (pPr.xml.split('>',1)[1][:260] if pPr is not None else None))
