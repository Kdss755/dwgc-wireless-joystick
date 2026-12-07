# -*- coding: utf-8 -*-
import re, sys
from docx import Document
TARGET = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
doc = Document(TARGET)
body = doc.element.body
print('tables:', len(doc.tables))
for i, t in enumerate(doc.tables):
    sizes = set()
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                for r in p.runs:
                    sizes.add(r.font.size.pt if r.font.size else None)
    print(i + 1, 'rows', len(t.rows), 'cols', len(t.columns), 'sizes', sorted(x for x in sizes if x is not None), 'first:', t.rows[0].cells[0].text[:24].replace('\n', ' '))

print('--- captions ---')
for p in doc.paragraphs:
    if p._p.getparent() is not body:
        continue
    tx = p.text.strip()
    if re.match(r'^(表|图)\d+\.\d+', tx):
        print(repr(tx[:30]), [r.font.size.pt if r.font.size else None for r in p.runs])

print('--- cover cells ---')
for row in doc.tables[0].rows:
    print([c.text for c in row.cells])

print('--- paragraphs around cover ---')
paras = [p for p in doc.paragraphs if p._p.getparent() is body]
for p in paras[:8]:
    print(repr(p.text[:40]), [r.font.size.pt if r.font.size else None for r in p.runs], p.paragraph_format.line_spacing)

print('--- ref paragraphs ---')
refs = [p for p in paras if re.match(r'^\[\d+\]', p.text.strip())]
print('count', len(refs))
for p in refs:
    print(p.text[:12], '| runs', len(p.runs), [r.text[:6] for r in p.runs][:3], [r.font.size.pt if r.font.size else None for r in p.runs])
print('--- citation runs ---')
tot = 0
for p in paras:
    for r in p.runs:
        if re.fullmatch(r'(\[\d+\])+', r.text or '') and r.font.superscript:
            tot += len(re.findall(r'\[\d+\]', r.text))
print('cites', tot)
