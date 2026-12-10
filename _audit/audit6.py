from docx import Document
from docx.oxml.ns import qn
import re
from collections import Counter

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def txt(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


def get(p, tag, attr):
    pr = p.find(qn("w:pPr"))
    e = pr.find(qn(tag)) if pr is not None else None
    return e.get(qn(attr)) if e is not None else None


def in_table(p):
    """是否在内层数据表（>=2列）内"""
    e = p
    while e is not None:
        if e.tag == qn("w:tbl"):
            g = e.find(qn("w:tblGrid"))
            if g is not None and len(g.findall(qn("w:gridCol"))) >= 2:
                return True
        e = e.getparent()
    return False


prose = [p for p in body.iter(qn("w:p")) if len(txt(p).strip()) >= 40 and not in_table(p)]
print("正文散文段", len(prose))
print(" 对齐", Counter(get(p, "w:jc", "w:val") for p in prose).most_common())
print(" 行距", Counter((get(p, "w:spacing", "w:line"), get(p, "w:spacing", "w:lineRule")) for p in prose).most_common(4))
print(" 首行", Counter(get(p, "w:ind", "w:firstLine") for p in prose).most_common(4))
print(" 左缩进", Counter(get(p, "w:ind", "w:left") for p in prose).most_common(4))
print(" 右缩进", Counter(get(p, "w:ind", "w:right") for p in prose).most_common(4))

# 字号在散文段中的分布（显式）
sz = Counter()
for p in prose:
    s = None
    runs = p.findall(qn("w:r"))
    for r in runs:
        rPr = r.find(qn("w:rPr"))
        e = rPr.find(qn("w:sz")) if rPr is not None else None
        if e is not None:
            s = e.get(qn("w:val"))
            break
    sz[s or "继承"] += 1
print(" 字号", sz.most_common())

# 纯数字段落
for p in body.iter(qn("w:p")):
    t = txt(p).strip()
    if t and re.match(r"^[1-9]\d*$", t):
        print("数字段:", t, "| 位置表内:", in_table(p))
# （n）段
for p in body.iter(qn("w:p")):
    t = txt(p).strip()
    if t and re.match(r"^（\d+）", t):
        print("（n）段:", t[:40])
