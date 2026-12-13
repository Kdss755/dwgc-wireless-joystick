# -*- coding: utf-8 -*-
import docx, re
from collections import Counter
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
cjk=re.compile(r'[\u4e00-\u9fff]')
n_digit=0; n_cjk=0; samples=[]
for p in d.element.body.iter(qn('w:p')):
    for r in p.iter(qn('w:r')):
        rPr=r.find(qn('w:rPr'))
        f=None
        if rPr is not None:
            rf=rPr.find(qn('w:rFonts'))
            if rf is not None: f=rf.get(qn('w:eastAsia'))
        if f=='黑体':
            t=''.join(x.text or '' for x in r.iter(qn('w:t')))
            if cjk.search(t):
                n_cjk+=1
                if len(samples)<12: samples.append(t[:20])
            else:
                n_digit+=1
print('黑体run：纯数字/字母',n_digit,'含中文',n_cjk)
print(samples)
for p in d.element.body.iter(qn('w:p')):
    for r in p.iter(qn('w:r')):
        rPr=r.find(qn('w:rPr'))
        if rPr is None: continue
        rf=rPr.find(qn('w:rFonts'))
        if rf is None: continue
        f=rf.get(qn('w:eastAsia'))
        if f in ('华文楷体','隶书','宋体'):
            print(f, repr(''.join(x.text or '' for x in r.iter(qn('w:t')))[:30]))
