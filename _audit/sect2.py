from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import re

P = r"D:\DWGC\_audit\模板A.docx"
d = Document(P)
body = d.element.body
ch = body[54]
ppr = ch.find(qn("w:pPr"))
sect = ppr.find(qn("w:sectPr"))
x = etree.tostring(sect, encoding="unicode")
x = re.sub(r' xmlns:[a-z0-9]+="[^"]*"', "", x)
print("SECT54:", x[:1200])
print()
last = body[65]
x2 = re.sub(r' xmlns:[a-z0-9]+="[^"]*"', "", etree.tostring(last, encoding="unicode"))
print("BODY SECT:", x2[:1200])
print()
# 检查 19..43 是否含分页符
for i in range(19, 44):
    e = body[i]
    br = [b.get(qn("w:type")) for b in e.iter(qn("w:br"))]
    pbb = e.find(qn("w:pPr") + "/" + qn("w:pageBreakBefore")) if e.find(qn("w:pPr")) is not None else None
    if br or pbb is not None:
        print("break at", i, br, pbb is not None)
