from docx import Document
from docx.oxml.ns import qn

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body
paras = list(body.iter(qn("w:p")))


def txt(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))

print(len(paras))
for i in range(60, min(len(paras), 130)):
    p = paras[i]
    has = "IMG" if p.find(".//" + qn("w:drawing")) is not None else "   "
    print(i, has, repr(txt(p)[-45:]))
