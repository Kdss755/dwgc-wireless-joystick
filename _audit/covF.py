from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import re
d = Document(r"D:\DWGC\_audit\tplF.docx")
def sh(el):
    s = etree.tostring(el, encoding="unicode")
    s = re.sub(r' xmlns:[a-zA-Z0-9]+="[^"]*"', '', s)
    s = re.sub(r' w:rsid[A-Za-z]*="[^"]*"', '', s)
    s = re.sub(r' w14:[A-Za-z]+="[^"]*"', '', s)
    return s
for i in (2,4,7,8,9,10,11,17,19,27,29,32):
    p = d.paragraphs[i]
    print("P%d:"%i, sh(p._p)[:500])
print("SEC3 title cell:", sh(d.tables[2].rows[0].cells[0]._tc.find(qn("w:p")))[:300])
print("SEC5 title cell:", sh(d.tables[4].rows[0].cells[0]._tc.find(qn("w:p")))[:300])
print("SEC3 grid:", [g.get(qn("w:w")) for g in d.tables[3]._tbl.find(qn("w:tblGrid"))])
print("SEC3 rows:", len(d.tables[3].rows))
