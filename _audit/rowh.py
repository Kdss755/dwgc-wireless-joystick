import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from docx.shared import Pt

SRC = r"D:\DWGC\_audit\r_new10.docx"
OUT = r"D:\DWGC\_audit\r_new11.docx"

d = docx.Document(SRC)

H = 1880  # twips, atLeast
n = 0
for tb in d.element.body.iter(qn("w:tbl")):
    rows = tb.findall(qn("w:tr"))
    for tr in rows:
        tcs = tr.findall(qn("w:tc"))
        first = "".join(x.text or "" for x in tcs[0].iter(qn("w:t"))).strip()
        if first.startswith("3(") or first.startswith("测试条件"):
            trPr = tr.find(qn("w:trPr"))
            if trPr is None:
                trPr = OxmlElement("w:trPr")
                tr.insert(0, trPr)
            h = trPr.find(qn("w:trHeight"))
            if h is None:
                h = OxmlElement("w:trHeight")
                trPr.append(h)
            h.set(qn("w:val"), str(H))
            h.set(qn("w:hRule"), "atLeast")
            n += 1
print("rows adjusted", n)

for tb in d.element.body.iter(qn("w:tbl")):
    for p in tb.iter(qn("w:p")):
        P = Paragraph(p, None)
        if P.text.strip().startswith("表2.3") and "（续）" in P.text:
            P.paragraph_format.space_before = Pt(6)
            print("title spacing reset")

d.save(OUT)
print("saved")
