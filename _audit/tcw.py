from docx import Document
from docx.oxml.ns import qn
d = Document(r"D:\DWGC\_audit\three_line.docx")
t = None
i=0
for tb in d.tables:
    for n in tb._tbl.iter(qn("w:tbl")):
        if n is tb._tbl: continue
        i+=1
        if i==1: t=n
        break
    if t is not None: break
for ri,tr in enumerate(t.findall(qn("w:tr"))):
    cw=[]
    for tc in tr.findall(qn("w:tc")):
        pr=tc.find(qn("w:tcPr")); w=pr.find(qn("w:tcW")); g=pr.find(qn("w:gridSpan"))
        cw.append((w.get(qn("w:w")) if w is not None else None, g.get(qn("w:val")) if g is not None else 1))
    print(ri, cw)
