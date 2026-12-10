from docx import Document
from docx.oxml.ns import qn

d = Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")

for outer in d.tables:
    for tb in outer._tbl.iter(qn("w:tbl")):
        rows = tb.findall(qn("w:tr"))
        txt = "".join(tb.itertext())[:20]
        if "任务书条款" not in txt:
            continue
        print("=== table", txt, "rows", len(rows))
        for idx in (0, 1, len(rows) - 1):
            trPr = rows[idx].find(qn("w:trPr"))
            b = {}
            if trPr is not None:
                for e in trPr:
                    n = e.tag.split("}")[1]
                    if n.endswith("Border"):
                        b[n.replace("Border", "")] = (e.get(qn("w:val")), e.get(qn("w:sz")))
            print("   row", idx, b)
        tbPr = tb.find(qn("w:tblPr"))
        tbB = tbPr.find(qn("w:tblBorders")) if tbPr is not None else None
        if tbB is not None:
            print("   tblB", {e.tag.split("}")[1]: (e.get(qn("w:val")), e.get(qn("w:sz"))) for e in tbB})
