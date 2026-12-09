from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import shutil

SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版-交叉引用.docx"
shutil.copyfile(SRC, SRC + ".tmp")
d = Document(SRC + ".tmp")
tc = d.tables[3].rows[-1].cells[0]._tc
kids = [c for c in tc if etree.QName(c).localname != "tcPr"]
removed = 0
while len(kids) > 1 and etree.QName(kids[-1]).localname == "p":
    t = "".join(x.text or "" for x in kids[-1].iter(qn("w:t"))).strip()
    if t:
        break
    tc.remove(kids.pop())
    removed += 1
print("removed", removed)
d.save(SRC + ".tmp")
shutil.move(SRC + ".tmp", SRC)
print("ok")
