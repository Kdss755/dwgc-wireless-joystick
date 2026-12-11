import docx
from docx.oxml.ns import qn
from lxml import etree

d = docx.Document(r"D:\DWGC\_audit\r_new5.docx")

tables = []
for tb in d.element.body.iter(qn("w:tbl")):
    txt = "".join(x.text or "" for x in tb.iter(qn("w:t")))
    if "3(1)" in txt or "3(6)" in txt or "3(8)" in txt:
        tables.append((tb, txt[:60]))

for i, (tb, t) in enumerate(tables):
    rows = tb.findall(qn("w:tr"))
    print("== table", i, "rows", len(rows))
    for j, tr in enumerate(rows):
        tcs = tr.findall(qn("w:tc"))
        first = "".join(x.text or "" for x in tcs[0].iter(qn("w:t"))).strip()
        lasttext = "".join(x.text or "" for x in tcs[-1].iter(qn("w:t"))).strip()[:24]
        borders = []
        for tc in tcs:
            tcPr = tc.find(qn("w:tcPr"))
            b = tcPr.find(qn("w:tcBorders")) if tcPr is not None else None
            if b is not None:
                bo = b.find(qn("w:bottom"))
                if bo is not None:
                    borders.append(bo.get(qn("w:sz")))
        print("  row", j, repr(first[:14]), "| bottom sz:", set(borders) or "-", "|", lasttext)
