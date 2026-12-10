from docx import Document
from docx.oxml.ns import qn

d = Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
for outer in d.tables:
    for tb in outer._tbl.iter(qn("w:tbl")):
        rows = tb.findall(qn("w:tr"))
        if len(rows) != 5:
            continue
        if not "".join(rows[0].itertext()).startswith("方案类型"):
            continue
        tbPr = tb.find(qn("w:tblPr"))
        for tag in ("tblCellMar", "tblBorders"):
            e = tbPr.find(qn("w:" + tag))
            print(tag, [(x.tag.split("}")[1], x.attrib) for x in e] if e is not None else None)
        for ri, tr in enumerate(rows):
            trPr = tr.find(qn("w:trPr"))
            h = None
            if trPr is not None and trPr.find(qn("w:trHeight")) is not None:
                th = trPr.find(qn("w:trHeight"))
                h = (th.get(qn("w:val")), th.get(qn("w:hRule")))
            # first paragraph spacing in first cell
            tc = tr.findall(qn("w:tc"))[0]
            p = tc.find(qn("w:p"))
            pPr = p.find(qn("w:pPr"))
            sp = pPr.find(qn("w:spacing")) if pPr is not None else None
            print(" r%d h=%s spacing=%s" % (ri, h, sp.attrib if sp is not None else None))
