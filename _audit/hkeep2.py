from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
TARGETS = ("2.3.3  软件部分", "2.3.4  测试与验证")
d = Document(P)
body = d.element.body


def ptext(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


n = 0
for p in body.iter(qn("w:p")):
    s = ptext(p).strip()
    if s not in TARGETS:
        continue
    pPr = p.find(qn("w:pPr"))
    if pPr is None:
        pPr = OxmlElement("w:pPr")
        p.insert(0, pPr)
    if pPr.find(qn("w:keepNext")) is None:
        pStyle = pPr.find(qn("w:pStyle"))
        idx = 0 if pStyle is None else list(pPr).index(pStyle) + 1
        pPr.insert(idx, OxmlElement("w:keepNext"))
        n += 1
        print("keepNext:", s)
d.save(P)
print("total", n)
