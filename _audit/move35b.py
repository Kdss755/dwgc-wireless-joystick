import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC = r"D:\DWGC\_audit\r_new6.docx"
OUT = r"D:\DWGC\_audit\r_new7.docx"

d = docx.Document(SRC)

A = B = None
for tb in d.element.body.iter(qn("w:tbl")):
    txt = "".join(x.text or "" for x in tb.iter(qn("w:t")))
    rows = tb.findall(qn("w:tr"))
    if "3(1)" in txt and "3(6)" not in txt and len(rows) <= 7:
        A = tb
    if "主要指标与验证方法（续）" in txt and len(rows) >= 4 and len(rows) <= 8:
        B = tb
print("A rows", len(A.findall(qn("w:tr"))), "B rows", len(B.findall(qn("w:tr"))))

rowsA = A.findall(qn("w:tr"))
target = None
for tr in rowsA:
    first = "".join(x.text or "" for x in tr.findall(qn("w:tc"))[0].iter(qn("w:t"))).strip()
    if "3(5)" in first:
        target = tr
print("target", target is not None)

rowsB = B.findall(qn("w:tr"))
anchor = rowsB[1]
A.remove(target)
anchor.addnext(target)

for tc in A.findall(qn("w:tr"))[-1].findall(qn("w:tc")):
    tcPr = tc.find(qn("w:tcPr"))
    if tcPr is None:
        tcPr = OxmlElement("w:tcPr")
        tc.insert(0, tcPr)
    bd = tcPr.find(qn("w:tcBorders"))
    if bd is None:
        bd = OxmlElement("w:tcBorders")
        tcPr.append(bd)
    bo = bd.find(qn("w:bottom"))
    if bo is None:
        bo = OxmlElement("w:bottom")
        bd.append(bo)
    bo.set(qn("w:val"), "single")
    bo.set(qn("w:sz"), "6")
    bo.set(qn("w:space"), "0")
    bo.set(qn("w:color"), "auto")

d.save(OUT)
print("saved")
