from docx import Document
from docx.oxml.ns import qn

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(SRC)
body = d.element.body
kids = list(body)
# 找到每个外框表后面到 sectPr 段落之间的空段，删除
removed = 0
for i, el in enumerate(kids):
    if el.tag != qn("w:tbl"):
        continue
    j = i + 1
    victims = []
    while j < len(kids):
        nxt = kids[j]
        if nxt.tag != qn("w:p"):
            break
        pPr = nxt.find(qn("w:pPr"))
        if pPr is not None and pPr.find(qn("w:sectPr")) is not None:
            break
        txt = "".join(t.text or "" for t in nxt.iter(qn("w:t")))
        if txt.strip():
            break
        victims.append(nxt)
        j += 1
    for v in victims:
        body.remove(v)
        removed += 1
d.save(SRC)
print("removed empty tail paras:", removed)
