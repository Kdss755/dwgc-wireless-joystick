from docx import Document
from docx.oxml.ns import qn
from lxml import etree

P = r"D:\DWGC\_audit\模板A.docx"
d = Document(P)
body = d.element.body
for i, ch in enumerate(body):
    if etree.QName(ch).localname != "p":
        continue
    ppr = ch.find(qn("w:pPr"))
    if ppr is not None and ppr.find(qn("w:sectPr")) is not None:
        sp = ppr.find(qn("w:sectPr"))
        print("sectPr at child", i, "type", sp.find(qn("w:type")).get(qn("w:val")) if sp.find(qn("w:type")) is not None else None)
        # 该段落文本
        print("   text", repr("".join(x.text or "" for x in ch.iter(qn("w:t")))))
    t = "".join(x.text or "" for x in ch.iter(qn("w:t")))
    if not t.strip() and 19 <= i <= 43:
        pass
print("--- empty paras 19..43 count:", sum(1 for i in range(19, 44)))
