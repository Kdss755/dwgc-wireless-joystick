# -*- coding: utf-8 -*-
import docx, re, sys
from docx.shared import Pt

path = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = docx.Document(path)

body = d.element.body
from docx.table import Table
from docx.text.paragraph import Paragraph

items = []
for child in body.iterchildren():
    tag = child.tag.split('}')[-1]
    if tag == 'p':
        p = Paragraph(child, d)
        items.append(('p', p.style.name, p.text.strip()))
    elif tag == 'tbl':
        t = Table(child, d)
        items.append(('tbl', 'TABLE', f'{len(t.rows)}x{len(t.columns)}'))

print("=== 段落/表格顺序（前 40 项） ===")
for k, it in enumerate(items[:40]):
    print(k, it[0], '|', it[1], '|', it[2][:80])

print("\n=== 标题结构 ===")
for k, it in enumerate(items):
    if it[0] == 'p' and (it[1].startswith('Heading') or it[1] in ('标题 1','标题 2','标题 3') or re.match(r'^第\s*\d+\s*章', it[2]) or re.match(r'^\d+(\.\d+)*\s', it[2])):
        print(k, it[1], '|', it[2][:60])

print("\n=== 统计 ===")
total = sum(len(it[2]) for it in items if it[0]=='p')
print('正文字符总数(含表格外):', total)
print('段落数:', sum(1 for it in items if it[0]=='p'), '表格数:', sum(1 for it in items if it[0]=='tbl'))
print('图片数:', len(d.inline_shapes))
