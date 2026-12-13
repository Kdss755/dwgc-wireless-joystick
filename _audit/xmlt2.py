# -*- coding: utf-8 -*-
import docx, re
from docx.table import Table
from docx.oxml.ns import qn
d=docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx")
t=next(x for x in [Table(el,d) for el in d.element.body.findall('.//'+qn('w:tbl'))] if x.rows[0].cells[0].text.strip()=='任务书条款')
pr=t._tbl.tblPr
xml=re.sub(r'xmlns:[a-z0-9]+="[^"]*"\s*','',pr.xml)
print(xml)
print('---- 表头 trPr ----')
tr=hdr=t.rows[0]._tr
tp=tr.find(qn('w:trPr'))
print(re.sub(r'xmlns:[a-z0-9]+="[^"]*"\s*','',tp.xml) if tp is not None else 'None')
print('---- 表头首格 tcPr ----')
tc=t.rows[0].cells[0]._tc
tcp=tc.find(qn('w:tcPr'))
print(re.sub(r'xmlns:[a-z0-9]+="[^"]*"\s*','',tcp.xml) if tcp is not None else 'None')
