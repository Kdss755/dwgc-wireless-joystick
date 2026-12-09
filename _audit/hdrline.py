from docx import Document
from docx.oxml.ns import qn
import shutil

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
shutil.copyfile(SRC, SRC + ".tmp")
d = Document(SRC + ".tmp")
n = 0
for tb in d.element.body.iter(qn("w:tbl")):
    grid = tb.find(qn("w:tblGrid"))
    if grid is None or len(grid.findall(qn("w:gridCol"))) < 2:
        continue
    trs = tb.findall(qn("w:tr"))
    for tc in trs[0].findall(qn("w:tc")):
        tcPr = tc.find(qn("w:tcPr"))
        bd = tcPr.find(qn("w:tcBorders")) if tcPr is not None else None
        if bd is None:
            continue
        bottom = bd.find(qn("w:bottom"))
        if bottom is not None and bottom.get(qn("w:val")) == "single":
            bottom.set(qn("w:sz"), "6")
            n += 1
print("changed cells", n)
d.save(SRC + ".tmp")
shutil.move(SRC + ".tmp", SRC)
print("saved", SRC)
