import docx
import re

d = docx.Document(r"D:\DWGC\项目数据记录与理论对照.docx")
for p in d.paragraphs:
    t = p.text.strip()
    if t and re.search(r"\d", t):
        print(t[:200])
for tb in d.tables:
    for tr in tb.rows:
        cells = [c.text.strip() for c in tr.cells]
        if any(cells):
            print(" | ".join(cells)[:220])
