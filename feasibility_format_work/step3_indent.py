# -*- coding: utf-8 -*-
"""参考文献段落缩进与列表制表位对齐。"""
import re
from docx import Document
from docx.shared import Twips
from docx.oxml.ns import qn

TARGET = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
doc = Document(TARGET)
body = doc.element.body
n = 0
for p in doc.paragraphs:
    if p._p.getparent() is not body:
        continue
    numPr = p._p.find(qn('w:pPr'))
    if numPr is None or numPr.find(qn('w:numPr')) is None:
        continue
    pf = p.paragraph_format
    pf.left_indent = Twips(420)
    pf.first_line_indent = Twips(-420)
    n += 1
    print('ref', p.text[:20])
doc.save(TARGET)
print('adjusted', n)
