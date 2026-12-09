from docx import Document
from docx.oxml.ns import qn
from lxml import etree

P = r"D:\DWGC\_audit\模板A.docx"
d = Document(P)
body = d.element.body
for idx in (45, 52, 56, 58, 61, 63):
    t = body[idx]
    pr = t.find(qn("w:tblPr"))
    print("=====", idx, "rows", len(t.findall(qn("w:tr"))))
    for c in pr:
        ln = etree.QName(c).localname
        print("   ", ln, dict(c.attrib) if ln != "tblBorders" else [(etree.QName(e).localname, e.get(qn("w:val")), e.get(qn("w:sz"))) for e in c])
    grid = t.find(qn("w:tblGrid"))
    print("    grid", [g.get(qn("w:w")) for g in grid])
    tr = t.findall(qn("w:tr"))[0]
    for tc in tr.findall(qn("w:tc")):
        w = tc.find(qn("w:tcPr") + "/" + qn("w:tcW")) if False else tc.find(qn("w:tcPr")).find(qn("w:tcW"))
        print("    tcW", w.get(qn("w:w")) if w is not None else None)
