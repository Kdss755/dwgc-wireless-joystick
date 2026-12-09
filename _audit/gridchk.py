from docx import Document
from docx.oxml.ns import qn
from lxml import etree
d = Document(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版-三线表.docx")
for tb in d.element.body.iter(qn("w:tbl")):
    grid = tb.find(qn("w:tblGrid"))
    ws = [int(g.get(qn("w:w"))) for g in grid.findall(qn("w:gridCol"))]
    if len(ws) >= 2:
        print(len(ws), ws, sum(ws))
