from docx import Document
from docx.oxml.ns import qn

d = Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
body = d.element.body
for i, p in enumerate(body.findall(qn("w:p"))):
    brs = p.findall(".//" + qn("w:br"))
    txt = "".join(t.text or "" for t in p.iter(qn("w:t")))
    if brs:
        print(i, repr(txt[:20]), [(b.get(qn("w:type")) ) for b in brs])
    if p.find(".//" + qn("w:sectPr")) is not None:
        print(i, "SECTPR", repr(txt[:20]))
