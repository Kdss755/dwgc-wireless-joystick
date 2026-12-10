from docx import Document
from docx.oxml.ns import qn

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
paras = list(d.element.body.iter(qn("w:p")))
for i in (78, 112):
    print("=== ", i)
    for r in paras[i].findall(qn("w:r")):
        ts = r.findall(qn("w:t"))
        print("  run:", repr("".join(t.text or "" for t in ts)))
