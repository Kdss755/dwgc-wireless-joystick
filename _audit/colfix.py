from docx import Document
from docx.oxml.ns import qn

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
NEW = [1075, 1700, 1130, 1470, 1305]

d = Document(SRC)
done = 0
for outer in d.tables:
    for tb in outer._tbl.iter(qn("w:tbl")):
        rows = tb.findall(qn("w:tr"))
        if len(rows) != 5:
            continue
        if not "".join(rows[0].itertext()).startswith("方案类型"):
            continue
        grid = tb.find(qn("w:tblGrid"))
        gcs = grid.findall(qn("w:gridCol"))
        for gc, w in zip(gcs, NEW):
            gc.set(qn("w:w"), str(w))
        for tr in rows:
            tcs = tr.findall(qn("w:tc"))
            if len(tcs) != len(NEW):
                continue
            for tc, w in zip(tcs, NEW):
                tcPr = tc.find(qn("w:tcPr"))
                cw = tcPr.find(qn("w:tcW")) if tcPr is not None else None
                if cw is not None:
                    cw.set(qn("w:w"), str(w))
                    cw.set(qn("w:type"), "dxa")
        done += 1
d.save(SRC)
print("colfix tables:", done)
