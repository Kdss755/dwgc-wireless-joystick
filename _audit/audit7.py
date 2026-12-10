import zipfile, re
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Twips

P = r"D:\DWGC\王阳-2025520957\李阳-物联网（3+2）-2023-01.docx".replace("王阳-2025520957\\", "王阳-2025520957-")
P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def ptext(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


# 1) 表格：字号、边框、宽度
print("== 内层表检查")
for t in body.iter(qn("w:tbl")):
    trs = t.findall(qn("w:tr"))
    ncol = len(trs[0].findall(qn("w:tc")))
    if len(trs) < 4 or ncol < 3:
        continue
    sizes = set()
    fonts = set()
    for tc in t.iter(qn("w:tc")):
        for r in tc.iter(qn("w:r")):
            rPr = r.find(qn("w:rPr"))
            if rPr is None:
                continue
            sz = rPr.find(qn("w:sz"))
            rf = rPr.find(qn("w:rFonts"))
            if sz is not None:
                sizes.add(sz.get(qn("w:val")))
            if rf is not None:
                fonts.add(rf.get(qn("w:eastAsia")))
    grid = t.find(qn("w:tblGrid"))
    wsum = sum(int(g.get(qn("w:w")) or 0) for g in grid.findall(qn("w:gridCol")))
    print("  rows=%d cols=%d 字号=%s 字体=%s 宽=%.2fcm" % (len(trs), ncol, sizes, fonts, wsum / 567))

# 2) 图注
print("== 图注")
for p in body.iter(qn("w:p")):
    s = ptext(p).strip()
    if s.startswith("图2."):
        szs = [t.get(qn("w:val")) for t in p.iter(qn("w:sz"))]
        print("  ", s, "sz=", szs)

# 3) 引用上标统计
sup = 0
bad = 0
txt_all = ""
for p in body.iter(qn("w:p")):
    t = ptext(p)
    txt_all += t
    for r in p.findall(qn("w:r")):
        rPr = r.find(qn("w:rPr"))
        va = rPr.find(qn("w:vertAlign")) if rPr is not None else None
        if va is not None and va.get(qn("w:val")) == "superscript":
            s = "".join(x.text or "" for x in r.findall(qn("w:t")))
            sup += len(re.findall(r"\[\d+\]", s)) if s.strip() else 0
print("== 上标引用实例:", sup)
print("== 句号后紧跟[, ] 的次数:", len(re.findall(r"。[\[［]\d", txt_all)))

# 4) 英文标点残留（正文中，不含参考文献）
print("== 英文标点：", [m for m in re.findall(r"[，。；：]\s*,|[,;:]\s?[^\dA-Za-z%\.]", txt_all)][:5])

# 5) 章节编号
nums = re.findall(r"^\s*(\d+(?:\.\d+)*)\s*[^0-9]", txt_all, re.M)
print("== 编号样本:", sorted(set(n for n in nums if len(n) <= 5))[:12])
print("== 含① :", txt_all.count("①"))
