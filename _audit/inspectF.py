from docx import Document
from docx.oxml.ns import qn
from lxml import etree
d = Document(r"D:\DWGC\_audit\tplF.docx")
body = d.element.body
print("body children:", [etree.QName(c).localname for c in body][:40])
print("tables:", len(d.tables), "paras:", len(d.paragraphs))
for i, t in enumerate(d.tables):
    rows = t._tbl.findall(qn("w:tr"))
    cols = [len(r.findall(qn("w:tc"))) for r in rows]
    print(i, "rows", len(rows), "cols", cols[:6])
print("sections", len(d.sections))
for s in d.sections:
    print(" page", round(s.page_width.cm,2), round(s.page_height.cm,2), "margins", round(s.left_margin.cm,2), round(s.right_margin.cm,2), round(s.top_margin.cm,2), round(s.bottom_margin.cm,2))
