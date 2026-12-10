from docx import Document
from docx.oxml.ns import qn
from lxml import etree

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
for p in d.element.body.iter(qn("w:p")):
    dr = p.find(".//" + qn("w:drawing"))
    if dr is None:
        continue
    s = etree.tostring(dr, pretty_print=True, encoding="unicode")
    s = "\n".join(l for l in s.splitlines() if any(k in l for k in
        ("srcRect", "stretch", "extent", "ext ", "blip", "docPr", "fillRect", "off")))
    print("-----")
    print(s[:900])
