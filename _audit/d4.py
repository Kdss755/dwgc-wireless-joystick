from docx import Document
from docx.oxml.ns import qn
from lxml import etree
d = Document(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx")
for t in d.tables:
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                for dr in p._p.iter(qn("w:drawing")):
                    root = dr.find(".//" + qn("wp:inline"))
                    root2 = dr.find(".//" + qn("wp:anchor"))
                    print("inline" if root is not None else ("anchor" if root2 is not None else "?"))

                break
            break
        break
