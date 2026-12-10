from docx import Document
from docx.oxml.ns import qn

d = Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")

for tb in d.tables:
    for tb2 in tb._tbl.iter(qn("w:tbl")):
        rows = tb2.findall(qn("w:tr"))
        if not rows:
            continue
        first = "".join(rows[0].itertext())[:14]
        if "任务书条款" not in first and "（续）" not in first:
            continue
        tbPr = tb2.find(qn("w:tblPr"))
        borderinfo = "no tblPr"
        if tbPr is not None:
            tbB = tbPr.find(qn("w:tblBorders"))
            if tbB is not None:
                borderinfo = {e.tag.split("}")[1]: (e.get(qn("w:val")), e.get(qn("w:sz"))) for e in tbB}
        print("===", first[:6], "rows", len(rows), borderinfo)
        # cell-level borders of first and last row
        for ri in (0, len(rows) - 1):
            tc = rows[ri].findall(qn("w:tc"))[0]
            tcPr = tc.find(qn("w:tcPr"))
            tcB = tcPr.find(qn("w:tcBorders")) if tcPr is not None else None
            print("   r%d tcB %s" % (ri, {e.tag.split("}")[1]: (e.get(qn("w:val")), e.get(qn("w:sz"))) for e in tcB} if tcB is not None else None))
