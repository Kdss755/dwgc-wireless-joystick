# -*- coding: utf-8 -*-
import docx, re
d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
seq=[]
def walk(container):
    for child in container.iterchildren():
        tag=child.tag.split('}')[-1]
        if tag=='p':
            from docx.text.paragraph import Paragraph
            seq.append(Paragraph(child,d).text)
        elif tag=='tbl':
            from docx.table import Table
            t=Table(child,d)
            for r in t.rows:
                for c in r.cells:
                    walk(c._tc)
walk(d.element.body)
res={}; cur='前言/封面'
for t in seq:
    s=t.strip()
    if re.match(r'^1\.本课题的目的', s): cur='第1章'
    elif re.match(r'^2\.本课题的任务', s): cur='第2章'
    elif re.match(r'^3\.完成本课题', s): cur='第3章'
    elif s.startswith('指导教师意见'): cur='指导教师意见'
    elif re.match(r'^2\.3\.4', s): cur+= '@2.3.4'
    res[cur]=res.get(cur,0)+len(re.sub(r'\s','',s))
for k,v in res.items(): print(f'{k:<12} {v:>6} 字')
print('总计', sum(res.values()))
