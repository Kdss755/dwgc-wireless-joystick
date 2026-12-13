# -*- coding: utf-8 -*-
import docx
from docx.table import Table
from docx.text.paragraph import Paragraph
d=docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx")
out=[]
def walk(c, depth=0):
    for ch in c.iterchildren():
        tag=ch.tag.split('}')[-1]
        if tag=='p':
            t=Paragraph(ch,d).text.strip()
            if t: out.append('  '*depth+'P|'+t)
        elif tag=='tbl':
            t=Table(ch,d)
            out.append('  '*depth+f'[T {len(t.rows)}x{len(t.columns)}]')
            for r in t.rows:
                for cell in r.cells:
                    walk(cell._tc, depth+1)
walk(d.element.body)
open(r"D:\DWGC\_audit\rev_text.txt","w",encoding="utf-8").write('\n'.join(out))
print(len(out))
