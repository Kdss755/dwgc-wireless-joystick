from docx import Document
from docx.oxml.ns import qn
import re

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def ptext(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


full = "".join(ptext(p) for p in body.iter(qn("w:p")))
print("总 [n] 出现次数:", len(re.findall(r"\[\d+\]", full)))
sup = 0
notsup = []
for h in body.iter(qn("w:hyperlink")):
    for r in h.findall(qn("w:r")):
        rPr = r.find(qn("w:rPr"))
        va = rPr.find(qn("w:vertAlign")) if rPr is not None else None
        s = "".join(x.text or "" for x in r.findall(qn("w:t")))
        if va is not None and va.get(qn("w:val")) == "superscript":
            sup += 1
        else:
            notsup.append(s)
print("hyperlink 内上标 run:", sup, "非上标:", notsup[:6])
print("anchor 数:", len(set(h.get(qn("w:anchor")) for h in body.iter(qn("w:hyperlink")))))
