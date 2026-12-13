# -*- coding: utf-8 -*-
import docx
from docx.table import Table
from docx.oxml.ns import qn
d=docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx")
t=next(x for x in [Table(el,d) for el in d.element.body.findall('.//'+qn('w:tbl'))] if x.rows[0].cells[0].text.strip()=='任务书条款')
print('rows',len(t.rows))
print('--- tblPr ---')
print(t._tbl.tblPr.xml[:1200])
print('--- 表头行 ---')
print(t.rows[0]._tr.xml[:900])
print('--- 第7行(搬来的) ---')
print(t.rows[6]._tr.xml[:1500])
