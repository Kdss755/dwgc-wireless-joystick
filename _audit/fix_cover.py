# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
n=0
for i,p in enumerate(d.element.body.iter(qn('w:p'))):
    for r in p.iter(qn('w:r')):
        t=''.join(x.text or '' for x in r.iter(qn('w:t')))
        if '刘 昶/ 王阳' in t:
            for x in r.iter(qn('w:t')): x.text=x.text.replace('刘 昶/ 王阳','刘 昶 / 王阳')
            n+=1
        if '2026年12月7日' in t and i<80:   # 仅封面
            for x in r.iter(qn('w:t')): x.text=x.text.replace('2026年12月7日','2026年12月13日')
            n+=1
print('cover 调整',n,'处')
d.save(F)
