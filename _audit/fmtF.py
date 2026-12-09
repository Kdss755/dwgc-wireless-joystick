from docx import Document
from docx.oxml.ns import qn
from lxml import etree
d = Document(r"D:\DWGC\_audit\tplF.docx")
def sh(el):
    return etree.tostring(el, encoding="unicode").split(" xmlns")[0]
print("FRAME0 tblPr:", sh(d.tables[0]._tbl.find(qn("w:tblPr"))))
print("FRAME0 grid:", [g.get(qn("w:w")) for g in d.tables[0]._tbl.find(qn("w:tblGrid"))])
print("FRAME1 tblPr:", sh(d.tables[1]._tbl.find(qn("w:tblPr"))))
print("FRAME1 grid:", [g.get(qn("w:w")) for g in d.tables[1]._tbl.find(qn("w:tblGrid"))])

tc1 = d.tables[1].rows[-1].cells[0]._tc
nested = [c for c in tc1 if etree.QName(c).localname=="tbl"][0]
print("NESTED tblPr:", sh(nested.find(qn("w:tblPr"))))
print("NESTED grid:", [g.get(qn("w:w")) for g in nested.find(qn("w:tblGrid"))])
row0 = nested.findall(qn("w:tr"))[0]
for tc in row0.findall(qn("w:tc"))[:3]:
    print("  tcPr:", sh(tc.find(qn("w:tcPr"))))
    p = tc.find(qn("w:p"))
    print("  pPr:", sh(p.find(qn("w:pPr"))) if p.find(qn("w:pPr")) is not None else None)
    print("  rPr:", sh(p.findall(qn("w:r"))[0].find(qn("w:rPr"))) if p.findall(qn("w:r")) else None)

print("--- heading p example")
p = tc1.findall(qn("w:p"))[1]
print(sh(p)[:600])
print("--- body p example")
p = tc1.findall(qn("w:p"))[2]
print(sh(p)[:600])
print("--- caption p")
p = tc1.findall(qn("w:p"))[4]
print(sh(p)[:600])
print("--- image p")
p = tc1.findall(qn("w:p"))[3]
print(sh(p)[:900])
