# -*- coding: utf-8 -*-
import docx, re, json
from docx.table import Table
from docx.text.paragraph import Paragraph
d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
idx=0; out=[]
def walk(container):
    global idx
    for child in container.iterchildren():
        tag=child.tag.split('}')[-1]
        if tag=='p':
            p=Paragraph(child,d); t=p.text.strip()
            if t:
                idx+=1
                cites=len(re.findall(r'\[\d+\]',t))
                out.append(f'{idx}\t{len(t)}\tcite{cites}\t{t[:38]}')
        elif tag=='tbl':
            t=Table(child,d)
            for r in t.rows:
                for c in r.cells:
                    walk(c._tc)
walk(d.element.body)
open(r"D:\DWGC\_audit\idx.txt","w",encoding="utf-8").write('\n'.join(out))
print('paras',idx)
