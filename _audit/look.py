from docx import Document
from docx.oxml.ns import qn
from lxml import etree

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def txt(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


paras = [p for p in body.iter(qn("w:p"))]
for i, p in enumerate(paras):
    t = txt(p).strip()
    if "如图2.1所示" in t or "如图2.2所示" in t or "图2.1" in t or "图2.2" in t:
        print("P%d: %s" % (i, t[:120]))

# §1 单元格尾部结构
tc1 = d.tables[0].rows[-1].cells[0]._tc
kids = [c for c in tc1 if etree.QName(c).localname != "tcPr"]
print("§1 kids", len(kids), [etree.QName(c).localname for c in kids[-8:]])
for k in kids[-6:]:
    if etree.QName(k).localname == "p":
        print("   tail p:", repr(txt(k)[:40]))
