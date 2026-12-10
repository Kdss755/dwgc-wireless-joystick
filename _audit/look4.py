from docx import Document
from docx.oxml.ns import qn

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def txt(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


paras = [p for p in body.iter(qn("w:p"))]
for i in range(0, 78):
    t = txt(paras[i]).strip()
    if len(t) > 30:
        print(i, len(t), repr(t[:60]))
