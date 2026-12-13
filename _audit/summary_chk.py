# -*- coding: utf-8 -*-
import docx, re
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
items=[]
def walk(c):
    for ch in c.iterchildren():
        t=ch.tag.split('}')[-1]
        if t=='p': items.append(Paragraph(ch,d))
        elif t=='tbl':
            for r in Table(ch,d).rows:
                for cc in r.cells: walk(cc._tc)
walk(d.element.body)
def chap(prefix):
    i=[k for k,x in enumerate(items) if x.text.startswith(prefix)][0]
    return i
i1=chap('1.本课题的目的'); i2=chap('2.本课题的任务'); i3=chap('3.完成本课题')
def cnt(a,b): return sum(len(items[k].text) for k in range(a,b))
print('总字(含表)',sum(len(x.text) for x in items))
print('第1章',cnt(i1,i2),'第2章',cnt(i2,i3),'第3章',cnt(i3,len(items)))
print('七个关键问题' in ''.join(x.text for x in items), '数据线6元' in ''.join(x.text for x in items))
refs=[x.text for x in items if re.match(r'^\[\d+\]',x.text.strip())]
print('参考文献',len(refs))
print('体感出现次数', ''.join(x.text for x in items).count('体感'))
