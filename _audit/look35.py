from docx import Document
from docx.oxml.ns import qn

d = Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")


def edges(tr):
    out = set()
    for tc in tr.findall(qn("w:tc")):
        tcPr = tc.find(qn("w:tcPr"))
        bd = tcPr.find(qn("w:tcBorders")) if tcPr is not None else None
        if bd is None:
            continue
        for e in bd:
            n = e.tag.split("}")[1]
            out.add((n, e.get(qn("w:val")), e.get(qn("w:sz"))))
    return sorted(out)


for outer in d.tables:
    for tb in outer._tbl.iter(qn("w:tbl")):
        rows = tb.findall(qn("w:tr"))
        txt = "".join(tb.itertext())
        if "主要指标与验证方法" not in txt:
            continue
        print("rows", len(rows), "| head:", "".join(rows[0].itertext())[:22])
        print("  r0:", edges(rows[0]))
        print("  r1:", edges(rows[1]))
        print("  rlast:", edges(rows[-1]))
