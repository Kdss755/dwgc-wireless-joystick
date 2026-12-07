import hashlib
from docx import Document
from docx.oxml.ns import qn

OLD = r"D:\DWGC\_backup\可行性报告_修订版_改排版前_20261207.docx"
NEW = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"

def info(p):
    d = Document(p)
    tabs = []
    for ti, t in enumerate(d.tables):
        rows = []
        for r in t.rows:
            rows.append([c.text.strip() for c in r.cells])
        widths = [c.width for c in t.columns]
        tabs.append({"i": ti, "rows": len(t.rows), "cols": len(t.columns),
                     "grid": [g.get(qn('w:w')) for g in t._tbl.find(qn('w:tblGrid'))],
                     "cells": rows, "tblW": t._tbl.find(qn('w:tblW')).get(qn('w:w')) if t._tbl.find(qn('w:tblW')) is not None else None})
    imgs = []
    for rel in d.part.rels.values():
        if "image" in rel.reltype:
            imgs.append(hashlib.sha1(rel.target_part.blob).hexdigest()[:12] + " " + rel.target_part.partname.split('/')[-1])
    blips = d.element.body.findall('.//' + qn('a:blip'))
    return d, tabs, sorted(imgs), len(blips)

d1, t1, i1, b1 = info(OLD)
d2, t2, i2, b2 = info(NEW)
print("表格数量 old=%d new=%d" % (len(t1), len(t2)))
print("图片(关系) old=%d new=%d" % (len(i1), len(i2)))
print("  old:", i1)
print("  new:", i2)
print("图片引用 blip old=%d new=%d" % (b1, b2))
# 对齐比较：老表从 1 开始（0 是封面表）
pairs = []
for idx in range(1, len(t1)):
    if idx-1 < len(t2) - 1 + 1:
        pass
old_tabs = t1[1:]
for k, ot in enumerate(old_tabs):
    if k >= len(t2):
        print("新增/缺少表", k); continue
    nt = t2[k]
    same_shape = (ot["rows"], ot["cols"]) == (nt["rows"], nt["cols"])
    same_grid = ot["grid"] == nt["grid"]
    same_cells = ot["cells"] == nt["cells"]
    same_w = ot["tblW"] == nt["tblW"]
    print("表%d: 行列old=%s new=%s 列宽一致=%s 文字一致=%s 表宽一致=%s" % (k+1, (ot["rows"], ot["cols"]), (nt["rows"], nt["cols"]), same_grid, same_cells, same_w))
    if not same_cells:
        for r in range(min(len(ot["cells"]), len(nt["cells"]))):
            if ot["cells"][r] != nt["cells"][r]:
                print("   差异行", r, ot["cells"][r][:1], "->", nt["cells"][r][:1])
