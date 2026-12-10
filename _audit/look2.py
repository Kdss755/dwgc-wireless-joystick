from docx import Document
from docx.oxml.ns import qn

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def txt(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


paras = [p for p in body.iter(qn("w:p"))]
for i in range(74, 120):
    p = paras[i]
    has_img = p.find(".//" + qn("w:drawing")) is not None or p.find(".//" + qn("w:pict")) is not None
    print(i, "[IMG]" if has_img else "", repr(txt(p)[:100]))
