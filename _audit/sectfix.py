from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(SRC)
body = d.element.body
n = 0
for p in body.findall(qn("w:p")):
    pPr = p.find(qn("w:pPr"))
    if pPr is None:
        continue
    sect = pPr.find(qn("w:sectPr"))
    if sect is None:
        continue
    txt = "".join(t.text or "" for t in p.iter(qn("w:t")))
    sp = pPr.find(qn("w:spacing"))
    if sp is None:
        sp = OxmlElement("w:spacing")
        pPr.insert(0, sp)
    sp.set(qn("w:before"), "0")
    sp.set(qn("w:after"), "0")
    sp.set(qn("w:line"), "20")
    sp.set(qn("w:lineRule"), "exact")
    rPr = pPr.find(qn("w:rPr"))
    if rPr is None:
        rPr = OxmlElement("w:rPr")
        pPr.append(rPr)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "2")
    rPr.append(sz)
    n += 1
    print("sect para:", repr(txt[:20]))
d.save(SRC)
print("patched", n)
