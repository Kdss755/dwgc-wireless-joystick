from docx import Document
from docx.oxml.ns import qn
from lxml import etree
d = Document(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx")
for i, t in enumerate(d.tables):
    for r in t.rows[:1]:
        trPr = r._tr.find(qn("w:trPr"))
        print(i, etree.tostring(trPr).decode()[:200] if trPr is not None else None)
