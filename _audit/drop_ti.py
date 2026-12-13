# -*- coding: utf-8 -*-
import docx
from docx.table import Table
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
T=[Table(el,d) for el in d.element.body.findall('.//'+qn('w:tbl'))]
t=next(x for x in T if x.rows[0].cells[0].text.strip()=='任务书条款')
# 删除体感行（最后一行）
tr=t.rows[-1]._tr
tr.getparent().remove(tr)
# 体感指标并入第 5 行第 3 列说明
c=t.rows[5].cells[2]
p=c.paragraphs[0]
p.runs[0].text='秒表计时；反复上下电20次逐项核对；USB电压电流表满电运行至关机；体感倾角以水平台与量角器逐点比对'
d.save(F)
t2=[Table(el,d) for el in d.element.body.findall('.//'+qn('w:tbl'))]
tt=next(x for x in t2 if x.rows[0].cells[0].text.strip()=='任务书条款')
print('行数',len(tt.rows))
