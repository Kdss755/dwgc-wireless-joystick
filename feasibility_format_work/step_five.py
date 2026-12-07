# -*- coding: utf-8 -*-
"""表内文字与图/表题注改为五号（10.5 磅）。"""
import re
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn

TARGET = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
doc = Document(TARGET)
body = doc.element.body

n_tbl = 0
for tbl in list(doc.tables)[1:-1]:      # 跳过封面（已无表）与末尾意见表
    for row in tbl.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(10.5)
                    n_tbl += 1

n_cap = 0
for p in doc.paragraphs:
    if p._p.getparent() is not body:
        continue
    if re.match(r'^(表|图)\d+\.\d+', p.text.strip()):
        for r in p.runs:
            r.font.size = Pt(10.5)
            n_cap += 1

doc.save(TARGET)
print('table runs', n_tbl, 'caption runs', n_cap)
