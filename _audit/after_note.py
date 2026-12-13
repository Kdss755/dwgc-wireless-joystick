# -*- coding: utf-8 -*-
import docx, re
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
note=None
for p in d.element.body.iter(qn('w:p')):
    t=''.join(x.text or '' for x in p.iter(qn('w:t')))
    if t.startswith('注：“任务书底线”'):
        note=p;break
print('note found', note is not None)
sib=note.getnext()
cnt=0
while sib is not None and cnt<10:
    tag=sib.tag.split('}')[-1]
    txt=''.join(x.text or '' for x in sib.iter(qn('w:t')))
    hasbr = sib.find('.//'+qn('w:br')) is not None
    brtype=''
    for br in sib.iter(qn('w:br')):
        brtype+= (br.get(qn('w:type')) or 'text')+' '
    print(cnt, tag, 'text=',repr(txt[:40]), 'br=',brtype)
    sib=sib.getnext(); cnt+=1
