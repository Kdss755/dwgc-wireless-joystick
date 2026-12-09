from docx import Document
from docx.oxml.ns import qn
from lxml import etree

p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版-交叉引用.docx"
d = Document(p)
tc = d.tables[5].rows[-1].cells[0]._tc
kids = [c for c in tc if etree.QName(c).localname != "tcPr"]
print("kids", len(kids))
for i, k in enumerate(kids):
    if etree.QName(k).localname != "p":
        print(i, "NOTP", etree.QName(k).localname)
        continue
    t = "".join(x.text or "" for x in k.iter(qn("w:t"))).strip()
    pr = k.find(qn("w:pPr"))
    sp = pr.find(qn("w:spacing")) if pr is not None else None
    print(i, repr(t[:28]), sp.attrib if sp is not None else None)
