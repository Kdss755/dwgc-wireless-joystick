import docx
from docx.oxml.ns import qn

SRC = r"D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx"
NEW = [840, 1200, 1850, 2962, 1900, 660]

d = docx.Document(SRC)
tb = d.tables[0]
grid = tb._tbl.find(qn("w:tblGrid"))
for gc, w in zip(grid.findall(qn("w:gridCol")), NEW):
    gc.set(qn("w:w"), str(w))
for r in tb.rows:
    tcs = r._tr.findall(qn("w:tc"))
    if len(tcs) != len(NEW):
        continue
    for tc, w in zip(tcs, NEW):
        tcPr = tc.find(qn("w:tcPr"))
        cw = tcPr.find(qn("w:tcW")) if tcPr is not None else None
        if cw is not None:
            cw.set(qn("w:w"), str(w))
            cw.set(qn("w:type"), "dxa")
print("widths set")
d.save(SRC)
