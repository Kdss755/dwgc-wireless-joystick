from docx import Document
from docx.oxml.ns import qn

d = Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
outer = d.tables[0]
for ri, tr in enumerate(outer._tbl.findall(qn("w:tr"))):
    for tc in tr.findall(qn("w:tc")):
        ps = tc.findall(qn("w:p"))
        print("row", ri, "paras", len(ps))
        for p in ps[-6:]:
            txt = "".join(t.text or "" for t in p.iter(qn("w:t")))
            pPr = p.find(qn("w:pPr"))
            sp = pPr.find(qn("w:spacing")) if pPr is not None else None
            print("   ", repr(txt[:24]), sp.attrib if sp is not None else None)
