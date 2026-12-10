from docx import Document
from docx.oxml.ns import qn

d = Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
for oi, outer in enumerate(d.tables):
    for tb in outer._tbl.iter(qn("w:tbl")):
        rows = tb.findall(qn("w:tr"))
        if not rows:
            continue
        tr0 = rows[0]
        cells = tr0.findall(qn("w:tc"))
        w = []
        for tc in cells:
            tcPr = tc.find(qn("w:tcPr"))
            cw = tcPr.find(qn("w:tcW")) if tcPr is not None else None
            w.append((cw.get(qn("w:w"), ) if cw is not None else None))
        print("outer%d rows=%d cols=%d" % (oi, len(rows), len(cells)), w, "".join(tr0.itertext())[:16])
