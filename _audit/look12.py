from docx import Document
from docx.oxml.ns import qn
from lxml import etree

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body
seq = []
for ch in body.iter():
    pass
tbls = [t for t in body.iter(qn("w:tbl"))]
print("tables", len(tbls))
for i, t in enumerate(tbls):
    trs = t.findall(qn("w:tr"))
    print("T%d rows=%d first=%r" % (i, len(trs),
          "".join(x.text or "" for x in trs[0].iter(qn("w:t")))[:25]))

# 检查表2.1 前后兄弟元素
for t in tbls:
    trs = t.findall(qn("w:tr"))
    if len(trs) == 11:
        par = t.getparent()
        kids = list(par)
        idx = kids.index(t)
        for k in kids[idx - 1: idx + 4]:
            tag = etree.QName(k).localname
            s = "".join(x.text or "" for x in k.iter(qn("w:t")))[:30]
            print(tag, "|", s)
