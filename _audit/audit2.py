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


# 默认样式
st = d.styles["Normal"]
print("Normal font", st.font.name, st.font.size)
dd = d.styles.element.find(qn("w:docDefaults"))
xml = etree.tostring(dd, encoding="unicode") if dd is not None else ""
print("docDefaults 片段", re.sub(r' xmlns:[^=]+="[^"]*"', '', xml)[:600])

print("bookmarks", [(b.get(qn("w:name"))) for b in body.iter(qn("w:bookmarkStart"))])
hls = list(body.iter(qn("w:hyperlink")))
print("hyperlinks", len(hls))

# 引用文本统计
paras = [p for p in body.iter(qn("w:p"))]
cites = []
for p in paras:
    t = txt(p)
    for m in re.finditer(r"\[(\d+)\]", t):
        cites.append((int(m.group(1)), t[max(0, m.start() - 12):m.end() + 4]))
print("引用文本共", len(cites))
order = []
for n, _ in cites:
    if n not in order:
        order.append(n)
print("首次出现顺序", order)

# 上标判断
sup = 0
plain = 0
for p in paras:
    for r in p.findall(qn("w:r")):
        t = "".join(x.text or "" for x in r.iter(qn("w:t")))
        if re.fullmatch(r"(\[\d+\])+", t.strip()):
            rPr = r.find(qn("w:rPr"))
            va = rPr.find(qn("w:vertAlign")) if rPr is not None else None
            if va is not None and va.get(qn("w:val")) == "superscript":
                sup += 1
            else:
                plain += 1
print("引用run 上标", sup, "普通", plain)

# 标题层次
for p in paras:
    t = txt(p).strip()
    if re.match(r"^(\d+(\.\d+)*)\s*[\u4e00-\u9fa5（]", t) and len(t) < 40 and not t.endswith("。"):
        print("H:", t[:40])

# 英文标点（正文，排除参考文献条目）
bad = []
for p in paras:
    t = txt(p).strip()
    if re.match(r"^[\[［]\d+[\]］]", t):
        continue
    for m in re.finditer(r"[\u4e00-\u9fa5][,;:!?()]|[,;:!?()][\u4e00-\u9fa5]", t):
        bad.append((t[max(0, m.start() - 18):m.end() + 12]))
print("正文英文标点处", len(bad))
for b in bad[:10]:
    print("   ", b)
