# -*- coding: utf-8 -*-
import copy
import docx
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)

# 1) 202 段去掉与表格重复的体感比对一句
paras=[]
def walk(c):
    for ch in c.iterchildren():
        tag=ch.tag.split('}')[-1]
        if tag=='p':
            p=Paragraph(ch,d)
            if p.text.strip(): paras.append(p)
        elif tag=='tbl':
            for r in Table(ch,d).rows:
                for cc in r.cells: walk(cc._tc)
walk(d.element.body)
p202=next(p for p in paras if p.text.startswith('测试在5 m同房间'))
for r in p202.runs:
    if '体感倾角以水平台与量角器逐点比对。' in r.text:
        r.text=r.text.replace('体感倾角以水平台与量角器逐点比对。','');break

# 2) 注缩短
note=next(p for p in paras if p.text.startswith('注：“任务书底线”列'))
for r in note.runs[1:]:
    r._element.getparent().remove(r._element)
note.runs[0].text='注：“任务书底线”列摘自任务书第四部分第3条的最低要求，同一指标取较严者判定。'

# 3) 表2.3 最后一行加 1.5 磅下框线
T=[Table(el,d) for el in d.element.body.findall('.//'+qn('w:tbl'))]
t=next(x for x in T if x.rows[0].cells[0].text.strip()=='任务书条款')
last=t.rows[-1]
for cell in last.cells:
    tcPr=cell._tc.get_or_add_tcPr()
    bd=tcPr.find(qn('w:tcBorders'))
    if bd is None:
        bd=tcPr.makeelement(qn('w:tcBorders'),{})
        tcPr.append(bd)
    b=bd.find(qn('w:bottom'))
    if b is None:
        b=bd.makeelement(qn('w:bottom'),{})
        bd.append(b)
    b.set(qn('w:val'),'single'); b.set(qn('w:sz'),'12'); b.set(qn('w:space'),'0'); b.set(qn('w:color'),'000000')
d.save(F)
print('ok')
