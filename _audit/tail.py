# -*- coding: utf-8 -*-
import docx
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
print('=== 第1章尾部段落 ===')
idx=[i for i,x in enumerate(items) if x.text.startswith('1.1 本课题目的及意义')][0]
end=[i for i,x in enumerate(items) if x.text.startswith('2.本课题的任务')][0]
for i in range(end-8,end):
    print(i,len(items[i].text),repr(items[i].text[:80]),'...',repr(items[i].text[-60:]))
print('=== 文档尾 20 段 ===')
for i in range(len(items)-20,len(items)):
    print(i,len(items[i].text),repr(items[i].text[:50]))
