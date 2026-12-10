from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import re
from collections import Counter

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def txt(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


def rinfo(p):
    fonts, sizes = set(), set()
    for r in p.findall(qn("w:r")):
        rPr = r.find(qn("w:rPr"))
        if rPr is None:
            continue
        f = rPr.find(qn("w:rFonts"))
        if f is not None:
            fonts.add(f.get(qn("w:eastAsia")) or f.get(qn("w:ascii")))
        s = rPr.find(qn("w:sz"))
        if s is not None:
            sizes.add(s.get(qn("w:val")))
    return fonts, sizes


def jc(p):
    pr = p.find(qn("w:pPr"))
    e = pr.find(qn("w:jc")) if pr is not None else None
    return e.get(qn("w:val")) if e is not None else None


rows = []
for p in body.iter(qn("w:p")):
    t = txt(p)
    if len(t.strip()) < 40:
        continue
    f, s = rinfo(p)
    rows.append((len(t), jc(p), tuple(sorted(s)), tuple(sorted(f)), t[:24]))

print("长段落数", len(rows))
print("长段落对齐", Counter(r[1] for r in rows).most_common())
print("长段落字号", Counter(r[2] for r in rows).most_common(6))
print("长段 五号样例", [r[4] for r in rows if r[2] == ("21",)][:6])
print("长段 小四样例", [r[4] for r in rows if r[2] == ("24",)][:4])
print("长段 无字号样例", [r[4] for r in rows if not r[2]][:8])

# ① 等编号
circ = []
for p in body.iter(qn("w:p")):
    t = txt(p)
    for m in re.finditer(r"[①②③④⑤⑥⑦⑧⑨]", t):
        circ.append(t[max(0, m.start() - 10):m.end() + 20])
print("正文含圈码处", len(circ))
for c in circ[:6]:
    print("   ", c)

# 图片信息
for sh in body.iter(qn("w:drawing")):
    ext = sh.find(".//" + qn("wp:extent"))
    cx = int(ext.get("cx")) / 360000
    cy = int(ext.get("cy")) / 360000
    print("图 宽%.2fcm 高%.2fcm" % (cx, cy))
for pic in body.iter(qn("w:pict")):
    v = pic.find(".//" + "{urn:schemas-microsoft-com:vml}shape")
    print("VML图", v.get("style") if v is not None else None)

# 表格宽度 vs 正文宽度
for i, tb in enumerate(body.iter(qn("w:tbl"))):
    grid = tb.find(qn("w:tblGrid"))
    if grid is None or len(grid.findall(qn("w:gridCol"))) < 2:
        continue
    w = sum(int(g.get(qn("w:w"))) for g in grid.findall(qn("w:gridCol")))
    print("内表%d 宽 %.2fcm" % (i, w / 567.0))
