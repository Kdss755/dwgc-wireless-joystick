from docx import Document
from docx.oxml.ns import qn
from lxml import etree
d = Document(r"D:\DWGC\_audit\tplF.docx")
def ptext(p):
    return "".join(t.text or "" for t in p._p.iter(qn("w:t"))).strip()
print("=== body paragraphs")
for i,p in enumerate(d.paragraphs):
    print(i, repr(ptext(p)[:70]))
print("=== tables")
for ti,t in enumerate(d.tables):
    print("-- table", ti)
    for ri,r in enumerate(t.rows):
        for ci,c in enumerate(r.cells):
            ps = c.paragraphs
            print("  cell",ri,ci,"paras",len(ps)
            , " | ".join(ptext(p)[:26] for p in ps[:4]))
