import re
from docx import Document
from docx.oxml.ns import qn
from lxml import etree
d = Document(r"D:\DWGC\_audit\var_b.docx")
tc = d.tables[0].rows[-1].cells[0]._tc
for tb in tc.iter(qn("w:tbl")):
    grid = tb.find(qn("w:tblGrid"))
    cols = [int(g.get(qn("w:w"))) for g in grid.findall(qn("w:gridCol"))]
    print("cols", len(cols), cols)
    for ri, tr in enumerate(tb.findall(qn("w:tr"))):
        tcs = tr.findall(qn("w:tc"))
        gs = [int(c.find(qn("w:tcPr")).find(qn("w:gridSpan")).get(qn("w:val"))) if c.find(qn("w:tcPr")).find(qn("w:gridSpan")) is not None else 1 for c in tcs]
        print("  row", ri, "cells", len(tcs), "sum", sum(gs), "nestedTbl", len(list(tr.iter(qn("w:tbl")))))
tbpr = tb.find(qn("w:tblPr"))
print("tblPr children:", [etree.QName(c).localname for c in tbpr])
tcp = tb.findall(qn("w:tr"))[0].findall(qn("w:tc"))[0].find(qn("w:tcPr"))
print("tcPr children:", [etree.QName(c).localname for c in tcp])
print("trPr children:", [[etree.QName(c).localname for c in tr.find(qn("w:trPr"))] if tr.find(qn("w:trPr")) is not None else None for tr in tb.findall(qn("w:tr"))][:3])
