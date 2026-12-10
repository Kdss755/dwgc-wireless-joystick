from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import re

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def txt(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


def ppr(p, tag):
    pr = p.find(qn("w:pPr"))
    if pr is None:
        return None
    return pr.find(qn(tag))


def rinfo(p):
    fonts, sizes = set(), set()
    for r in p.findall(qn("w:r")):
        rPr = r.find(qn("w:rPr"))
        if rPr is None:
            continue
        f = rPr.find(qn("w:rFonts"))
        if f is not None:
            fonts.add((f.get(qn("w:ascii")), f.get(qn("w:eastAsia")), f.get(qn("w:hAnsi"))))
        s = rPr.find(qn("w:sz"))
        if s is not None:
            sizes.add(s.get(qn("w:val")))
    return fonts, sizes


paras = [p for p in body.iter(qn("w:p"))]
stats = {"body": [], "cap": [], "ref": []}
cite_paras = 0
cites = []
for p in paras:
    t = txt(p).strip()
    if not t:
        continue
    if re.match(r"^[图表]\s*\d", t):
        stats["cap"].append((t[:40], rinfo(p), ppr(p, "w:jc"), ppr(p, "w:spacing")))
    elif re.match(r"^[\[［]\d+[\]］]", t):
        stats["ref"].append((t[:30], rinfo(p), ppr(p, "w:spacing")))
    else:
        stats["body"].append((t[:30], rinfo(p), ppr(p, "w:jc"), ppr(p, "w:ind"), ppr(p, "w:spacing")))

# 统计正文字体字号分布
from collections import Counter
font_cnt = Counter()
size_cnt = Counter()
for t, (fonts, sizes), jc, ind, sp in stats["body"]:
    for f in fonts:
        font_cnt[f] += 1
    for s in sizes:
        size_cnt[s] += 1
print("正文段落数", len(stats["body"]))
print("字体分布", font_cnt.most_common(8))
print("字号分布", size_cnt.most_common(8))

jc_cnt = Counter(jc.get(qn("w:val")) if jc is not None else "缺省(both?)" for _, _, jc, _, _ in stats["body"])
print("对齐分布", jc_cnt.most_common())

ind_cnt = Counter()
for t, _, _, ind, _ in stats["body"]:
    if ind is None:
        ind_cnt["无ind"] += 1
    else:
        ind_cnt["firstLine=%s" % ind.get(qn("w:firstLine"))] += 1
print("缩进分布", ind_cnt.most_common(6))

sp_cnt = Counter()
for _, _, _, _, sp in stats["body"]:
    if sp is None:
        sp_cnt["无spacing"] += 1
    else:
        sp_cnt["line=%s/%s" % (sp.get(qn("w:line")), sp.get(qn("w:lineRule")))] += 1
print("行距分布", sp_cnt.most_common(6))

print("图注/表注", len(stats["cap"]))
for t, (fonts, sizes), jc, sp in stats["cap"]:
    print("  ", t, "字号", sizes, "字体", fonts, "行距", sp.get(qn("w:line")) if sp is not None else None)
print("参考文献条目", len(stats["ref"]))
print("  样例字号", stats["ref"][:3] and [x[1][1] for x in stats["ref"][:3]])

# 表格内字号
tbl_sizes = Counter()
tbl_fonts = Counter()
for tb in body.iter(qn("w:tbl")):
    grid = tb.find(qn("w:tblGrid"))
    if grid is None or len(grid.findall(qn("w:gridCol"))) < 2:
        continue
    for p in tb.iter(qn("w:p")):
        fonts, sizes = rinfo(p)
        for s in sizes:
            tbl_sizes[s] += 1
        for f in fonts:
            tbl_fonts[f] += 1
print("表内字号", tbl_sizes.most_common(5))
print("表内字体", tbl_fonts.most_common(5))

# 英文标点
bad = []
for i, p in enumerate(paras):
    t = txt(p)
    if not t:
        continue
    for m in re.finditer(r"[\u4e00-\u9fa5][,;:!?]", t):
        bad.append((t[max(0, m.start() - 15):m.end() + 10]))
print("中文后紧跟英文标点处", len(bad))
for b in bad[:8]:
    print("   ", b)

# 引用顺序与数量
cite_seq = []
for p in paras:
    for h in p.iter(qn("w:hyperlink")):
        a = h.get(qn("w:anchor"))
        if a and a.startswith("ref"):
            cite_seq.append(int(a[3:]))
print("超链接引用数", len(cite_seq))
order = []
for n in cite_seq:
    if n not in order:
        order.append(n)
print("首次出现顺序", order)
