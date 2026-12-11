from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
p = r"D:\DWGC\项目问题与解决记录.docx"
d = Document(p)
t = d.tables[0]
grid = [700, 1150, 2750, 1900, 1150, 1422]
for g, wv in zip(t._tbl.tblGrid.gridCol_lst, grid):
    g.set(qn("w:w"), str(wv))
for row in t.rows:
    for tc, wv in zip(row._tr.findall(qn("w:tc")), grid):
        tcPr = tc.find(qn("w:tcPr"))
        for el in tcPr.findall(qn("w:tcW")):
            tcPr.remove(el)
        tcW = OxmlElement("w:tcW"); tcW.set(qn("w:w"), str(wv)); tcW.set(qn("w:type"), "dxa")
        tcPr.insert(0, tcW)
# tblW 同步
tblPr = t._tbl.tblPr
for el in tblPr.findall(qn("w:tblW")):
    el.set(qn("w:w"), str(sum(grid)))
d.save(p)
print("新列宽", grid, sum(grid))
