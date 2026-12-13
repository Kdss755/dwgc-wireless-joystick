# -*- coding: utf-8 -*-
import docx, re
from docx.table import Table
from docx.text.paragraph import Paragraph

path = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = docx.Document(path)

out = []

def walk(container, depth=0):
    for child in container.iterchildren() if hasattr(container, 'iterchildren') else []:
        tag = child.tag.split('}')[-1]
        if tag == 'p':
            p = Paragraph(child, d)
            t = p.text.strip()
            if t:
                out.append(('  '*depth) + 'P|' + t)
        elif tag == 'tbl':
            t = Table(child, d)
            out.append(('  '*depth) + f'[TABLE {len(t.rows)}x{len(t.columns)}]')
            for row in t.rows:
                for cell in row.cells:
                    walk(cell._tc, depth+1)

walk(d.element.body)
txt = '\n'.join(out)
print(txt)
print('\n=====统计=====')
allchars = sum(len(x.split('|',1)[1]) for x in out if '|' in x and x.split('|')[0].strip()=='P')
print('字符总数:', len(re.sub(r'\s','',txt)))
