# -*- coding: utf-8 -*-
import docx
from docx.table import Table
from docx.text.paragraph import Paragraph
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F); items=[]
def walk(c):
    for ch in c.iterchildren():
        t=ch.tag.split('}')[-1]
        if t=='p': items.append(Paragraph(ch,d))
        elif t=='tbl':
            for r in Table(ch,d).rows:
                for cc in r.cells: walk(cc._tc)
walk(d.element.body)
targets=['，指标常以“流畅”“不卡”描述，难以复现',
 '从单一输出走向HID与数据流双模，从出厂校准走向用户自助校准与在线诊断，性能评价也从主观手感转向可测量的时延、丢包与抖动。',
 '这既区别于封闭的商用方案，也补上了开源方案在指标与诊断上的空白。',
 '面向缓变量的采集系统则未考虑回中抖动、扳机线性度等游戏场景特有的问题。']
for t in targets:
    hits=[(i,r.text) for i,p in enumerate(items) for r in p.runs if t in r.text]
    print(len(t), bool(hits), hits[:1])
