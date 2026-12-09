from docx import Document
from docx.oxml.ns import qn
import re
p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版.docx"
d = Document(p)
cnt = 0
for pp in d.element.body.iter(qn("w:p")):
    ts = pp.findall(qn("w:r"))
    full = "".join("".join(t.text or "" for t in r.iter(qn("w:t"))) for r in ts)
    if re.search(r"\[\d+\]", full):
        cnt += 1
        if cnt <= 12:
            print(repr(full[:90]))
            print("   runs:", [("".join(t.text or "" for t in r.iter(qn("w:t"))))[:20] for r in ts if r.findall(qn("w:t"))][:8])
print("paras with cite", cnt)
