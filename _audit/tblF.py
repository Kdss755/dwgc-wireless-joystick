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
tc1 = d.tables[1].rows[-1].cells[0]._tc
nested = [c for c in tc1 if etree.QName(c).localname=="tbl"][0]
trs = nested.findall(qn("w:tr"))
print("rows", len(trs), [len(r.findall(qn("w:tc"))) for r in trs])
for ri in (0,1,len(trs)-1):
    tr = trs[ri]
    tc = tr.findall(qn("w:tc"))[0]
    print("row",ri,"tcPr:", sh(tc.find(qn("w:tcPr")))[:300])
print("trPr sample:", sh(trs[0].find(qn("w:trPr")))[:200] if trs[0].find(qn("w:trPr")) is not None else None)
print("last trPr:", sh(trs[-1].find(qn("w:trPr")))[:200] if trs[-1].find(qn("w:trPr")) is not None else None)
