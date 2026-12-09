from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import re
p = r"C:\Users\Admin\Downloads\吴英-2023442234-张崇溪-物联网23-02.docx"
d = Document(p)
ps = [pp for pp in d.element.body.iter(qn("w:p"))]
for i,pp in enumerate(ps):
    t = "".join(x.text or "" for x in pp.iter(qn("w:t")))
    if "参考文献" in t:
        print("HIT", i, repr(t[:20]))
        for j in range(i, i+4):
            pj = ps[j]
            tj = "".join(x.text or "" for x in pj.iter(qn("w:t")))
            pr = pj.find(qn("w:pPr"))
            print("  ", j, repr(tj[:70]), [etree.QName(c).localname for c in pr] if pr is not None else None,
                  pr.find(qn("w:numPr")) is not None if pr is not None else None)
        break
