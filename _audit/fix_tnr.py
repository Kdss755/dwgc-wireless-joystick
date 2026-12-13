# -*- coding: utf-8 -*-
"""把纯数字/字母 run 从黑体改为 Times New Roman（校方要求）。"""
import docx, re
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
cjk=re.compile(r'[\u4e00-\u9fff]')
n=0
for r in d.element.body.iter(qn('w:r')):
    rPr=r.find(qn('w:rPr'))
    if rPr is None: continue
    rf=rPr.find(qn('w:rFonts'))
    if rf is None: continue
    if rf.get(qn('w:eastAsia'))!='黑体': continue
    t=''.join(x.text or '' for x in r.iter(qn('w:t')))
    if not t.strip() or cjk.search(t): continue
    rf.set(qn('w:ascii'),'Times New Roman')
    rf.set(qn('w:hAnsi'),'Times New Roman')
    rf.set(qn('w:cs'),'Times New Roman')
    rf.set(qn('w:eastAsia'),'宋体')
    if rf.get(qn('w:hint')): del rf.attrib[qn('w:hint')]
    n+=1
print('改为 TNR 的 run:',n)
d.save(F)
