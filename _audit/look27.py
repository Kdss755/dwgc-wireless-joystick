from docx import Document
from docx.oxml.ns import qn

d = Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
for tb in d.tables:
    for tb2 in tb._tbl.iter(qn("w:tbl")):
        rows = tb2.findall(qn("w:tr"))
        if len(rows) < 2:
            continue
        all_txt = "".join(tb2.itertext())
        if "（续）" not in all_txt:
            continue
        print("=== rows", len(rows))
        for ri in range(min(3, len(rows))):
            tc = rows[ri].findall(qn("w:tc"))[0]
            tcPr = tc.find(qn("w:tcPr"))
            tcB = tcPr.find(qn("w:tcBorders")) if tcPr is not None else None
            print("  r%d %s" % (ri, {e.tag.split("}")[1]: (e.get(qn("w:val")), e.get(qn("w:sz"))) for e in tcB} if tcB is not None else None))
