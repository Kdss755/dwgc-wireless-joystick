from docx import Document
from docx.oxml.ns import qn
d = Document(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版.docx")
tbs = [tb for tb in d.element.body.iter(qn("w:tbl")) if len(tb.find(qn("w:tblGrid")).findall(qn("w:gridCol")))>=2]
tb = tbs[3]
grid = [g.get(qn("w:w")) for g in tb.find(qn("w:tblGrid")).findall(qn("w:gridCol"))]
print("grid", grid)
for i, tr in enumerate(tb.findall(qn("w:tr"))[:3]):
    for j, tc in enumerate(tr.findall(qn("w:tc"))):
        txt = "".join(t.text or "" for t in tc.iter(qn("w:t")))
        w = tc.find(qn("w:tcPr")).find(qn("w:tcW")).get(qn("w:w"))
        print(i, j, w, repr(txt[:30]))
    print()
