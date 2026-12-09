from docx import Document
from docx.oxml.ns import qn
from lxml import etree

F = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx"
d = Document(F)
body = d.element.body
tbls = [c for c in body if c.tag == qn("w:tbl")]
t2 = tbls[1]
for n in t2.findall(".//" + qn("w:tbl")):
    if n is t2:
        continue
    pr = n.find(qn("w:tblPr"))
    print("nested tblPr:", [(etree.QName(c).localname, dict(c.attrib)) for c in pr])
    grid = [g.get(qn("w:w")) for g in n.find(qn("w:tblGrid"))]
    print("grid", grid)
    row = n.findall(qn("w:tr"))[0]
    for i, tc in enumerate(row.findall(qn("w:tc"))):
        pr2 = tc.find(qn("w:tcPr"))
        print("  tc", i, [(etree.QName(c).localname, dict(c.attrib)) for c in pr2])
        p = tc.find(qn("w:p"))
        x = etree.tostring(p, encoding="unicode")
        x = x.split(">", 1)[1][:300]
        print("     p:", x[:200])
    break
