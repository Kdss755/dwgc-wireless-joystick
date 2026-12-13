# -*- coding: utf-8 -*-
import docx, re
from docx.table import Table
from docx.text.paragraph import Paragraph
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
seq=[]
def walk(c):
    for ch in c.iterchildren():
        tag=ch.tag.split('}')[-1]
        if tag=='p':
            seq.append(Paragraph(ch,d).text)
        elif tag=='tbl':
            for r in Table(ch,d).rows:
                for cc in r.cells: walk(cc._tc)
walk(d.element.body)
res={}; cur='封面'
for t in seq:
    s=t.strip()
    if re.match(r'^1\.本课题的目的',s): cur='第1章'
    elif re.match(r'^2\.本课题的任务',s): cur='第2章'
    elif re.match(r'^3\.完成本课题',s): cur='第3章'
    elif s.startswith('指导教师意见'): cur='意见'
    res[cur]=res.get(cur,0)+len(re.sub(r'\s','',s))
for k,v in res.items(): print(k, v)
print('总计', sum(res.values()))
