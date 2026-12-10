from docx import Document
from docx.oxml.ns import qn

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body
tbls = list(body.iter(qn("w:tbl")))


def rt(tr):
    return " ".join("".join(t.text or "" for t in tc.iter(qn("w:t"))) for tc in tr.findall(qn("w:tc")))[:40]


for i, t in enumerate(tbls):
    trs = t.findall(qn("w:tr"))
    print("T%d rows=%d" % (i, len(trs)))
    if len(trs) in (5, 13, 10, 11) :
        for j, tr in enumerate(trs):
            print("   ", j, rt(tr))
