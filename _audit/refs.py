from docx import Document
from docx.oxml.ns import qn
p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版.docx"
d = Document(p)
ps = list(d.element.body.iter(qn("w:p")))
start = None
for i,pp in enumerate(ps):
    t = "".join(x.text or "" for x in pp.iter(qn("w:t"))).strip()
    if t == "参考文献":
        start = i
print("heading", start)
for pp in ps[start:start+18]:
    t = "".join(x.text or "" for x in pp.iter(qn("w:t"))).strip()
    print(repr(t[:80]))
