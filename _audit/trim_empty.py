from docx import Document
from docx.oxml.ns import qn

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def ptext(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


paras = list(body.iter(qn("w:p")))
removed = 0
for i in range(1, len(paras) - 1):
    p = paras[i]
    if ptext(p).strip() or p.find(".//" + qn("w:drawing")) is not None:
        continue
    prev = ""
    for j in range(i - 1, -1, -1):
        if ptext(paras[j]).strip():
            prev = ptext(paras[j])
            break
    nxt = ""
    for j in range(i + 1, len(paras)):
        if ptext(paras[j]).strip():
            nxt = ptext(paras[j])
            break
    if "如表2.1所示" in prev and nxt.startswith("表2.1"):
        p.getparent().remove(p)
        removed += 1
d.save(P)
print("removed", removed)
