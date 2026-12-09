from docx import Document
from docx.oxml.ns import qn
from lxml import etree

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(SRC)
body = d.element.body
for i, ch in enumerate(body):
    ln = etree.QName(ch).localname
    if ln != "p":
        continue
    ppr = ch.find(qn("w:pPr"))
    if ppr is None:
        print(i, "no pPr |", repr("".join(x.text or "" for x in ch.iter(qn("w:t")))[:20]))
        continue
    kids = [etree.QName(k).localname for k in ppr]
    sp = ppr.find(qn("w:spacing"))
    sect = "SECTPR" if ppr.find(qn("w:sectPr")) is not None else ""
    print(i, "pPr:", kids, sect,
          "line", sp.get(qn("w:line")) if sp is not None else None,
          "|", repr("".join(x.text or "" for x in ch.iter(qn("w:t")))[:25]))
