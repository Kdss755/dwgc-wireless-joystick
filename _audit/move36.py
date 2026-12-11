import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC = r"D:\DWGC\_audit\r_new5.docx"
OUT = r"D:\DWGC\_audit\r_new6.docx"

d = docx.Document(SRC)

A = B = None
for tb in d.element.body.iter(qn("w:tbl")):
    txt = "".join(x.text or "" for x in tb.iter(qn("w:t")))
    if "3(1)" in txt and "3(7)" in txt:
        A = tb
    if "主要指标与验证方法（续）" in txt:
        B = tb
print("A", A is not None, "B", B is not None)

rowsA = A.findall(qn("w:tr"))
# 定位 3(6) 与 3(7)
move_rows = []
for tr in rowsA:
    first = "".join(x.text or "" for x in tr.findall(qn("w:tc"))[0].iter(qn("w:t"))).strip()
    if "3(6)" in first or "3(7)" in first:
        move_rows.append(tr)
print("moving", len(move_rows))

rowsB = B.findall(qn("w:tr"))
anchor = rowsB[1]  # 表头行
for tr in move_rows:
    A.remove(tr)
    anchor.addnext(tr)
    anchor = tr

# 上半表最后一行（3(5)）加 0.75 磅细底线
lastA = A.findall(qn("w:tr"))[-1]
for tc in lastA.findall(qn("w:tc")):
    tcPr = tc.find(qn("w:tcPr"))
    if tcPr is None:
        tcPr = OxmlElement("w:tcPr")
        tc.insert(0, tcPr)
    bd = tcPr.find(qn("w:tcBorders"))
    if bd is None:
        bd = OxmlElement("w:tcBorders")
        tcPr.append(bd)
    bo = bd.find(qn("w:bottom"))
    if bo is None:
        bo = OxmlElement("w:bottom")
        bd.append(bo)
    bo.set(qn("w:val"), "single")
    bo.set(qn("w:sz"), "6")
    bo.set(qn("w:space"), "0")
    bo.set(qn("w:color"), "auto")

# 确认 B 末行仍是 1.5 磅粗底
lastB = B.findall(qn("w:tr"))[-1]
firstB = "".join(x.text or "" for x in lastB.findall(qn("w:tc"))[0].iter(qn("w:t"))).strip()
print("B last row:", firstB)

d.save(OUT)
print("saved")
