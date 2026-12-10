import re
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def ptext(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


pat = re.compile(r"^(?:[1-9]\d?(?:\.\d+){0,2}\s*[\u4e00-\u9fa5]|参考文献|指导教师意见)")
n = 0
for p in body.iter(qn("w:p")):
    s = ptext(p).strip()
    if not s or len(s) > 24:
        continue
    if not pat.match(s):
        continue
    pPr = p.find(qn("w:pPr"))
    if pPr is None:
        pPr = OxmlElement("w:pPr")
        p.insert(0, pPr)
    if pPr.find(qn("w:keepNext")) is not None:
        continue
    pStyle = pPr.find(qn("w:pStyle"))
    idx = 0 if pStyle is None else list(pPr).index(pStyle) + 1
    pPr.insert(idx, OxmlElement("w:keepNext"))
    n += 1
    print("keepNext:", s)

d.save(P)
print("total", n)
