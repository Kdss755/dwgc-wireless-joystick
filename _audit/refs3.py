from docx import Document
from docx.oxml.ns import qn
p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版.docx"
d = Document(p)
ps = list(d.element.body.iter(qn("w:p")))
for i in range(286, 306):
    if i >= len(ps): break
    t = "".join(x.text or "" for x in ps[i].iter(qn("w:t"))).strip()
    print(i, repr(t[:70]))
