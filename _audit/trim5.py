from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import shutil

SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版-交叉引用.docx"
shutil.copyfile(SRC, SRC + ".tmp")
d = Document(SRC + ".tmp")
tc = d.tables[5].rows[-1].cells[0]._tc
kids = [c for c in tc if etree.QName(c).localname != "tcPr"]
# 找准“签字前”的纯空段，删掉 2 个
empties = [k for k in kids[3:] if etree.QName(k).localname == "p"
           and not "".join(x.text or "" for x in k.iter(qn("w:t"))).strip()]
removed = 0
for k in empties:
    if removed < 2:
        tc.remove(k)
        removed += 1
print("removed", removed)
d.save(SRC + ".tmp")
shutil.move(SRC + ".tmp", SRC)
print("ok")
