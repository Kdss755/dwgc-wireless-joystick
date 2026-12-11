import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from docx.shared import Pt

SRC = r"D:\DWGC\_audit\r_new10.docx"
OUT = r"D:\DWGC\_audit\r_new13.docx"

d = docx.Document(SRC)

# 1) 续表题恢复 6 磅段前
for tb in d.element.body.iter(qn("w:tbl")):
    for p in tb.iter(qn("w:p")):
        P = Paragraph(p, None)
        if P.text.strip().startswith("表2.3") and "（续）" in P.text:
            P.paragraph_format.space_before = Pt(6)

# 2) 续表题行 + 表头行 全部段落加 keepNext，试着成块下移
hits = 0
for tb in d.element.body.iter(qn("w:tbl")):
    rows = tb.findall(qn("w:tr"))
    if len(rows) < 3:
        continue
    first = "".join(x.text or "" for x in rows[0].findall(qn("w:tc"))[0].iter(qn("w:t")))
    if "（续）" not in "".join(x.text or "" for x in tb.iter(qn("w:t"))):
        continue
    for idx in (0, 1):
        for p in rows[idx].iter(qn("w:p")):
            pPr = p.find(qn("w:pPr"))
            if pPr is None:
                pPr = OxmlElement("w:pPr")
                p.insert(0, pPr)
            if pPr.find(qn("w:keepNext")) is None:
                kn = OxmlElement("w:keepNext")
                pPr.insert(0, kn)
            hits += 1
    # 同时给表头行最后一格段落也加上
print("keepNext paragraphs", hits)

d.save(OUT)
print("saved")
