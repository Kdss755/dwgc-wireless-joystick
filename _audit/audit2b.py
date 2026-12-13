# -*- coding: utf-8 -*-
import re, zipfile, docx
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

F = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
B = r"D:\DWGC\_backup\可行性报告_改体感加精简前_20261212.docx"

for path, tag in [(B, '改前'), (F, '改后')]:
    z = zipfile.ZipFile(path)
    xml = z.read('word/document.xml').decode('utf-8')
    print(tag, 'hyperlink:', xml.count('<w:hyperlink'), '书签:', xml.count('<w:bookmarkStart'),
          'fldSimple:', xml.count('fldSimple'), 'REF域:', len(re.findall(r'REF _Ref', xml)))
    z.close()

d = docx.Document(F)
items = []
def walk(c):
    for ch in c.iterchildren():
        t = ch.tag.split('}')[-1]
        if t == 'p':
            items.append(Paragraph(ch, d))
        elif t == 'tbl':
            for r in Table(ch, d).rows:
                for cc in r.cells:
                    walk(cc._tc)
walk(d.element.body)

print('\n-- 长段落中非 20 磅行距 --')
for p in items:
    t = p.text.strip()
    if len(t) <= 60:
        continue
    ls = p.paragraph_format.line_spacing
    if ls is None or isinstance(ls, (int, float)) or abs(getattr(ls, 'pt', 0) - 20) > 0.1:
        print('  ', repr(ls), '|', t[:36])

print('\n-- 楷体/隶书 --')
for p in items:
    for r in p.runs:
        ea = None
        if r._element.rPr is not None and r._element.rPr.rFonts is not None:
            ea = r._element.rPr.rFonts.get(qn('w:eastAsia'))
        if ea in ('楷体_GB2312', '隶书'):
            print('  ', ea, '|', p.text.strip()[:40])
            break

print('\n-- 空段 --')
for i, p in enumerate(items):
    if not p.text.strip():
        prev = next((items[j].text.strip()[:22] for j in range(i - 1, -1, -1) if items[j].text.strip()), '')
        nxt = next((items[j].text.strip()[:22] for j in range(i + 1, len(items)) if items[j].text.strip()), '')
        print(f'  #{i} 前:{prev} 后:{nxt}')

print('\n-- 六个关键问题 --')
for p in items:
    if '关键问题' in p.text:
        print('  ', p.text.strip()[:70])
