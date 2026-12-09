from docx import Document
from docx.oxml.ns import qn
from lxml import etree
d = Document(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版.docx")
for tb in d.element.body.iter(qn("w:tbl")):
    g = tb.find(qn("w:tblGrid"))
    if len(g.findall(qn("w:gridCol"))) < 2: continue
    trs = tb.findall(qn("w:tr"))
    print("table rows", len(trs))
    for i,tr in enumerate(trs[:3]):
        pr = tr.find(qn("w:trPr"))
        print("  row", i, [etree.QName(x).localname for x in pr] if pr is not None else None)
