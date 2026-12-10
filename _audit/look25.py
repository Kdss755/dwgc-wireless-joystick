from docx import Document
from docx.oxml.ns import qn

d = Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")

for i, tb in enumerate(d.tables):
    for tb2 in tb._tbl.iter(qn("w:tbl")):
        rows = tb2.findall(qn("w:tr"))
        if not rows:
            continue
        first = "".join(rows[0].itertext())[:14]
        if "任务书条款" not in first and "（续）" not in first:
            continue
        print("===", first, len(rows))
        for ri in range(len(rows)):
            cells = rows[ri].findall(qn("w:tc"))
            for ci, tc in enumerate(cells):
                for p in tc.findall(qn("w:p")):
                    pPr = p.find(qn("w:pPr"))
                    if pPr is None:
                        continue
                    pB = pPr.find(qn("w:pBdr"))
                    if pB is None:
                        continue
                    print("  r%d c%d %s" % (ri, ci, [(e.tag.split("}")[1], e.get(qn("w:val")), e.get(qn("w:sz"))) for e in pB]))
            break
        print("   last row r%d" % (len(rows) - 1))
        last = rows[-1]
        for ci, tc in enumerate(last.findall(qn("w:tc"))):
            for p in tc.findall(qn("w:p")):
                pPr = p.find(qn("w:pPr"))
                pB = pPr.find(qn("w:pBdr")) if pPr is not None else None
                t = "".join(p.itertext())[:10]
                print("   rlast c%d %r %s" % (ci, t, [(e.tag.split("}")[1], e.get(qn("w:val")), e.get(qn("w:sz"))) for e in pB] if pB is not None else None))
