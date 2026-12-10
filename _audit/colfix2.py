from docx import Document
from docx.oxml.ns import qn

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(SRC)
n = 0
for outer in d.tables:
    for tb in outer._tbl.iter(qn("w:tbl")):
        rows = tb.findall(qn("w:tr"))
        if len(rows) != 5:
            continue
        if not "".join(rows[0].itertext()).startswith("方案类型"):
            continue
        for tr in rows:
            for tc in tr.findall(qn("w:tc")):
                for p in tc.findall(qn("w:p")):
                    pPr = p.find(qn("w:pPr"))
                    if pPr is None:
                        from docx.oxml import OxmlElement
                        pPr = OxmlElement("w:pPr")
                        p.insert(0, pPr)
                    sp = pPr.find(qn("w:spacing"))
                    if sp is None:
                        from docx.oxml import OxmlElement
                        sp = OxmlElement("w:spacing")
                        pPr.append(sp)
                    sp.set(qn("w:line"), "220")
                    sp.set(qn("w:lineRule"), "exact")
                    n += 1
d.save(SRC)
print("tightened paragraphs:", n)
