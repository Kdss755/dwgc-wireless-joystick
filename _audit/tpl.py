import sys
from docx import Document
from docx.oxml.ns import qn
from lxml import etree

P = r"D:\DWGC\_audit\模板A.docx"
d = Document(P)
body = d.element.body
print("sections", len(d.sections), "children", len(body))
def txt(e):
    return "".join(t.text or "" for t in e.iter(qn("w:t")))
for i, ch in enumerate(body):
    tag = etree.QName(ch).localname
    if tag == "p":
        ppr = ch.find(qn("w:pPr"))
        st = ppr.find(qn("w:pStyle")) if ppr is not None else None
        sid = st.get(qn("w:val")) if st is not None else ""
        print(f"{i:3d} P[{sid}] {txt(ch)[:90]}")
    elif tag == "tbl":
        print(f"{i:3d} TBL rows={len(ch.findall(qn('w:tr')))} | {txt(ch)[:70]}")
    else:
        print(f"{i:3d} {tag}")
