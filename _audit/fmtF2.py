from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import re
d = Document(r"D:\DWGC\_audit\tplF.docx")
def sh(el):
    s = etree.tostring(el, encoding="unicode")
    s = re.sub(r' xmlns:[a-zA-Z0-9]+="[^"]*"', '', s)
    s = re.sub(r' w:rsid[A-Za-z]*="[^"]*"', '', s)
    return s
print("FRAME tblPr:", sh(d.tables[0]._tbl.find(qn("w:tblPr")))[:500])
tcf = d.tables[0].rows[0].cells[0]._tc
print("TITLE CELL p:", sh(tcf.find(qn("w:p")))[:600])
tc1 = d.tables[1].rows[-1].cells[0]._tc
nested = [c for c in tc1 if etree.QName(c).localname=="tbl"][0]
print("NESTED tblPr:", sh(nested.find(qn("w:tblPr")))[:600])
print("NESTED grid:", [g.get(qn("w:w")) for g in nested.find(qn("w:tblGrid"))])
row0 = nested.findall(qn("w:tr"))[0]
tc = row0.findall(qn("w:tc"))[0]
print(" tcPr:", sh(tc.find(qn("w:tcPr")))[:400])
p = tc.find(qn("w:p"))
print(" pPr:", sh(p.find(qn("w:pPr")))[:300] if p.find(qn("w:pPr")) is not None else None)
print(" rPr:", sh(p.findall(qn("w:r"))[0].find(qn("w:rPr")))[:300] if p.findall(qn("w:r")) else None)
for idx in (1,2,4,54):
    p = tc1.findall(qn("w:p"))[idx]
    print("P%d:"%idx, sh(p)[:700])
