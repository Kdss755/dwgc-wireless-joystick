from docx import Document
from docx.oxml.ns import qn
from lxml import etree
p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx"
d = Document(p)
def desc(el):
    if el is None: return None
    return {etree.QName(c).localname: dict((etree.QName(k).localname, v) for k, v in c.attrib.items()) for c in el}
i = 0
for t in d.tables:
    for n in t._tbl.iter(qn("w:tbl")):
        if n is t._tbl:
            continue
        i += 1
        pr = n.find(qn("w:tblPr"))
        b = pr.find(qn("w:tblBorders")) if pr is not None else None
        print("table", i, desc(b))
        if i >= 5: break
    if i >= 5: break
