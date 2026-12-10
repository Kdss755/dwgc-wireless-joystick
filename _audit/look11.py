from docx import Document
from docx.oxml.ns import qn
from lxml import etree

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
for p in d.element.body.iter(qn("w:p")):
    s = "".join(t.text or "" for t in p.iter(qn("w:t"))).strip()
    if "（续）" in s:
        print(repr(s))
        pPr = p.find(qn("w:pPr"))
        print(etree.tostring(pPr, pretty_print=True, encoding="unicode"))
