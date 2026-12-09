from docx import Document
from docx.oxml.ns import qn

p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版-交叉引用.docx"
d = Document(p)
body = d.element.body
bms = list(body.iter(qn("w:bookmarkStart")))
hls = list(body.iter(qn("w:hyperlink")))
print("bookmarks", len(bms), "links", len(hls))
print("names", [b.get(qn("w:name")) for b in bms])
for pp in list(body.iter(qn("w:p"))):
    t = "".join(x.text or "" for x in pp.iter(qn("w:t")))
    if t.strip().startswith("[1]") or t.strip().startswith("[15]"):
        print(repr(t[:60]))
print("anchors", sorted({h.get(qn("w:anchor")) for h in hls}))
