from docx import Document
from docx.oxml.ns import qn
from lxml import etree
d = Document(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版.docx")
tbs = [tb for tb in d.element.body.iter(qn("w:tbl")) if len(tb.find(qn("w:tblGrid")).findall(qn("w:gridCol")))>=2]
tb = tbs[3]
for i,tr in enumerate(tb.findall(qn("w:tr"))):
    ps = list(tr.iter(qn("w:p")))
    print(i, [ [etree.QName(x).localname for x in p.find(qn("w:pPr"))] for p in ps][:2])
