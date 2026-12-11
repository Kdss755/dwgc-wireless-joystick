# -*- coding: utf-8 -*-
"""把三张表锁成固定布局，列宽与每行 tcW 统一；并让“目 录”标题不进目录域。"""
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

DOC = r"D:\DWGC\项目问题与解决记录.docx"
W = 9072  # 版面文字宽（twips）

# 表0 六列：排序·价值 / 问题 / 现象与根因 / 解决动作 / 收益与代价 / 证据位置
NEW_GRID = {
    0: [700, 1250, 2850, 2000, 1250, 1022],
}


def w_attr(el, val):
    el.set(qn("w:w"), str(int(val)))
    el.set(qn("w:type"), "dxa")


doc = Document(DOC)

for ti, tbl in enumerate(doc.tables):
    tblPr = tbl._tbl.tblPr
    # 去掉旧的宽度/布局，重设
    for tag in ("w:tblW", "w:tblLayout"):
        for el in tblPr.findall(qn(tag)):
            tblPr.remove(el)

    grid = (NEW_GRID.get(ti)
            or [int(g.get(qn("w:w"))) for g in tbl._tbl.tblGrid.gridCol_lst])
    if ti in NEW_GRID:
        for g, wv in zip(tbl._tbl.tblGrid.gridCol_lst, grid):
            g.set(qn("w:w"), str(wv))

    total = sum(grid)
    tblW = OxmlElement("w:tblW"); w_attr(tblW, total); tblPr.append(tblW)
    layout = OxmlElement("w:tblLayout"); layout.set(qn("w:type"), "fixed"); tblPr.append(layout)

    # 每行单元格宽度对齐网格
    bad = 0
    for row in tbl.rows:
        tcs = row._tr.findall(qn("w:tc"))
        if len(tcs) != len(grid):
            bad += 1
            continue
        for tc, wv in zip(tcs, grid):
            tcPr = tc.find(qn("w:tcPr"))
            if tcPr is None:
                tcPr = OxmlElement("w:tcPr"); tc.insert(0, tcPr)
            for el in tcPr.findall(qn("w:tcW")):
                tcPr.remove(el)
            tcW = OxmlElement("w:tcW"); w_attr(tcW, wv); tcPr.insert(0, tcW)
    print(f"表{ti}: 列宽 {grid} 合计 {total}，列数不匹配行 {bad}")

# 目录标题不进 TOC 域（outlineLvl 设为正文级）
for p in doc.paragraphs:
    if p.text.strip() == "目　录" or p.text.strip() == "目录":
        pPr = p._p.get_or_add_pPr()
        for el in pPr.findall(qn("w:outlineLvl")):
            pPr.remove(el)
        lvl = OxmlElement("w:outlineLvl"); lvl.set(qn("w:val"), "9"); pPr.append(lvl)
        print("已把目录标题移出大纲：", p.text.strip())
        break

doc.save(DOC)
print("saved")
