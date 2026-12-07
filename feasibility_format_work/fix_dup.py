# -*- coding: utf-8 -*-
"""删除残留的上标手工引用标记（保留域内的 REF 结果）。"""
import re
from docx import Document
from docx.oxml.ns import qn

TARGET = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
doc = Document(TARGET)
body = doc.element.body
removed = 0
for p in doc.paragraphs:
    if p._p.getparent() is not body:
        continue
    depth = 0
    for r in list(p.runs):
        el = r._element
        fld = el.findall('.//' + qn('w:fldChar'))
        for f in fld:
            t = f.get(qn('w:fldCharType'))
            if t == 'begin':
                depth += 1
            elif t == 'end':
                depth = max(0, depth - 1)
        if fld:
            continue
        txt = r.text or ''
        if depth == 0 and re.fullmatch(r'(\[\d+\])+', txt.strip()) and r.font.superscript:
            el.getparent().remove(el)
            removed += 1
doc.save(TARGET)
print('removed', removed)
