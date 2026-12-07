from docx import Document
from docx.shared import Pt
from lxml import etree
p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = Document(p)
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
def walk_all(doc):
    body = doc.element.body
    for r in body.iter(W+"r"):
        yield r
hits = {}
for r in walk_all(d):
    rPr = r.find(W+"rPr")
    fonts = []
    if rPr is not None:
        f = rPr.find(W+"rFonts")
        if f is not None:
            for k in ("ascii","hAnsi","eastAsia"):
                v = f.get(W+k)
                if v: fonts.append((k,v))
        sz = rPr.find(W+"sz")
        b = rPr.find(W+"b")
    txt = "".join(t.text or "" for t in r.iter(W+"t"))
    if not txt.strip(): continue
    fs = dict(fonts)
    for key in set(fs.values()):
        if key in ("楷体","隶书","KaiTi","LiSu","KaiTi_GB2312"):
            hits.setdefault(key, []).append(txt)
for k,v in hits.items():
    print("=== %s: %d 段" % (k, len(v)))
    for t in v[:20]:
        print("   ", t[:60])
