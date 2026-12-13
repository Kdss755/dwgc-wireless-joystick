# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
note=None
for p in d.element.body.iter(qn('w:p')):
    t=''.join(x.text or '' for x in p.iter(qn('w:t')))
    if t.startswith('注：“任务书底线”'):
        note=p;break
removed=0
sib=note.getnext()
while sib is not None and sib.tag==qn('w:p'):
    txt=''.join(x.text or '' for x in sib.iter(qn('w:t')))
    if txt.strip()=='' and sib.find('.//'+qn('w:br')) is None:
        nxt=sib.getnext()
        sib.getparent().remove(sib)
        removed+=1
        sib=nxt
    else:
        break
print('删除空段', removed)
d.save(F)
