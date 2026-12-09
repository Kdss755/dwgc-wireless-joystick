from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import re
d = Document(r"D:\DWGC\_audit\var_ts1.docx")
tc = d.tables[0].rows[-1].cells[0]._tc
tb = list(tc.iter(qn("w:tbl")))[0]
s = etree.tostring(tb, pretty_print=True, encoding="unicode")
s = re.sub(r' xmlns:[a-zA-Z0-9]+="[^"]*"', '', s)
print(s[:3500])
