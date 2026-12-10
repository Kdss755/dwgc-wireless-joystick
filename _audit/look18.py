from docx import Document
from docx.oxml.ns import qn

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def ptext(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


paras = list(body.iter(qn("w:p")))
for i, p in enumerate(paras):
    if ptext(p).strip():
        continue
    if p.find(".//" + qn("w:drawing")) is not None:
        continue
    prev = ""
    for j in range(i - 1, -1, -1):
        if ptext(paras[j]).strip():
            prev = ptext(paras[j])[-24:]
            break
    nxt = ""
    for j in range(i + 1, len(paras)):
        if ptext(paras[j]).strip():
            nxt = ptext(paras[j])[:24]
            break
    print(i, "|", prev, "||", nxt)
