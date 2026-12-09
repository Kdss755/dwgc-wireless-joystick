from docx import Document
from docx.oxml.ns import qn
from lxml import etree
d = Document(r"D:\DWGC\_audit\three_line.docx")
i=0
for t in d.tables:
    for n in t._tbl.iter(qn("w:tbl")):
        if n is t._tbl: continue
        i+=1
        pr = n.find(qn("w:tblPr"))
        tw = pr.find(qn("w:tblW")); lay = pr.find(qn("w:tblLayout"))
        grid = [g.get(qn("w:w")) for g in n.find(qn("w:tblGrid"))]
        print(i, tw.get(qn("w:w")) if tw is not None else None, tw.get(qn("w:type")) if tw is not None else None,
              lay.get(qn("w:type")) if lay is not None else None, grid, sum(map(int, grid)))
        if i>=5: break
    if i>=5: break
