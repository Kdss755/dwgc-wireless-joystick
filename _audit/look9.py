from docx import Document
from docx.oxml.ns import qn
from lxml import etree

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
tbls = list(d.element.body.iter(qn("w:tbl")))
for t in tbls:
    trs = t.findall(qn("w:tr"))
    if len(trs) == 13 and len(trs[0].findall(qn("w:tc"))) == 5:
        for tag, tr in (("first", trs[0]), ("last", trs[-1])):
            tc = tr.findall(qn("w:tc"))[0]
            tcb = tc.find(qn("w:tcPr")).find(qn("w:tcBorders"))
            s = etree.tostring(tcb, pretty_print=True, encoding="unicode")
            print(tag, "\n", s)
