from docx import Document
from docx.oxml.ns import qn
from lxml import etree
SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = Document(SRC)
sp = d.sections[1]._sectPr
pgb = sp.find(qn("w:pgBorders"))
print("before:", etree.tostring(pgb, encoding="unicode"))
for side in ("top", "left", "bottom", "right"):
    e = pgb.find(qn("w:" + side))
    e.set(qn("w:sz"), "6")
    e.set(qn("w:space"), "6")
print("after :", etree.tostring(pgb, encoding="unicode"))
d.save(SRC)
print("saved")
