# -*- coding: utf-8 -*-
import docx
from docx.shared import Cm
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
tbls=d.element.body.findall('.//w:tbl')
print('nested tbl count',len(tbls))
for i,t in enumerate(tbls):
    txt=''.join(x.text or '' for x in t.iter(qn('w:t')))
    if '任务书底线' in txt[:200]:
        print('--- 表2.3 index',i)
        grid=t.find(qn('w:tblGrid'))
        ws=[int(g.get(qn('w:w'))) for g in grid.findall(qn('w:gridCol'))]
        print('grid twips',ws,'sum',sum(ws),'=',sum(ws)/567*2.54,'cm')
        tblPr=t.find(qn('w:tblPr'))
        print(tblPr.xml[:600].replace('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"','')[:600])
        for r in t.findall(qn('w:tr'))[:2]:
            for tc in r.findall(qn('w:tc')):
                p=tc.find(qn('w:p'))
                pPr=p.find(qn('w:pPr'))
                print('  cell pPr:', (pPr.xml.split('>',1)[1][:300] if pPr is not None else None))
