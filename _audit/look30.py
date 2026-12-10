from docx import Document
from docx.oxml.ns import qn

d = Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
for oi, outer in enumerate(d.tables):
    for tb in outer._tbl.iter(qn("w:tbl")):
        rows = tb.findall(qn("w:tr"))
        if len(rows) < 4:
            continue
        grid = tb.find(qn("w:tblGrid"))
        cols = [int(g.get(qn("w:w"))) if g.get(qn("w:w")) else 0 for g in grid.findall(qn("w:gridCol"))] if grid is not None else []
        tbPr = tb.find(qn("w:tblPr"))
        info = {}
        for tag in ("tblW", "tblLayout", "tblInd", "jc"):
            e = tbPr.find(qn("w:" + tag)) if tbPr is not None else None
            if e is not None:
                info[tag] = {k.split("}")[1]: v for k, v in e.attrib.items()}
        print("outer%d rows=%d" % (oi, len(rows)), "grid", cols, "sum", sum(cols), info)
