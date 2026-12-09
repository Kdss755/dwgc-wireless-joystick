from docx import Document
from docx.oxml.ns import qn
from lxml import etree
d = Document(r"D:\DWGC\_audit\three_line.docx")
i=0; t=None
for tb in d.tables:
    for n in tb._tbl.iter(qn("w:tbl")):
        if n is tb._tbl: continue
        i+=1
        if i==2: t=n
        break
    if t is not None: break
for ri,tr in enumerate(t.findall(qn("w:tr"))):
    trPr = tr.find(qn("w:trPr"))
    print(ri, etree.tostring(trPr).decode().split("xmlns")[0][:160] if trPr is not None else None)
