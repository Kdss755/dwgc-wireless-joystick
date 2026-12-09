from docx import Document
from docx.oxml.ns import qn
from lxml import etree

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(SRC)
tbls = [c for c in d.element.body if c.tag == qn("w:tbl")]
print("frames", len(tbls))
for fi, fr in enumerate(tbls):
    print("=== frame", fi)
    for t in fr.findall(".//" + qn("w:tbl")):
        if t is fr:
            continue
        pr = t.find(qn("w:tblPr"))
        tw = pr.find(qn("w:tblW"))
        lay = pr.find(qn("w:tblLayout"))
        grid = [g.get(qn("w:w")) for g in t.find(qn("w:tblGrid")).findall(qn("w:gridCol"))]
        row0 = t.findall(qn("w:tr"))[0]
        tcw = []
        for tc in row0.findall(qn("w:tc")):
            p = tc.find(qn("w:tcPr"))
            w = p.find(qn("w:tcW")) if p is not None else None
            tcw.append((w.get(qn("w:w")) if w is not None else None, w.get(qn("w:type")) if w is not None else None))
        print("  tblW", tw.get(qn("w:w"), ), tw.get(qn("w:type")) if tw is not None else None,
              "layout", lay.get(qn("w:type")) if lay is not None else None,
              "grid", grid, "tcW", tcw)
