from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import re
d = Document(r"D:\DWGC\_audit\tplF.docx")
tc = d.tables[1].rows[-1].cells[0]._tc
ps = [c for c in tc if etree.QName(c).localname=="p"]
p = ps[2]
s = etree.tostring(p, encoding="unicode")
s = re.sub(r' xmlns:[a-zA-Z0-9]+="[^"]*"', '', s)
print(s[:2000])
print("=== image rels")
for rel in d.part.rels.values():
    if rel.reltype.endswith("/image"):
        print(rel.rId, rel.target_part.partname, len(rel.target_part.blob))
