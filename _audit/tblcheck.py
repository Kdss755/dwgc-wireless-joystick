from docx import Document
from docx.oxml.ns import qn
from lxml import etree

p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版-交叉引用.docx"
d = Document(p)
tbs = [tb for tb in d.element.body.iter(qn("w:tbl"))]


def bdesc(el):
    if el is None:
        return "none"
    return ",".join("%s=%s/%s" % (etree.QName(c).localname, c.get(qn("w:val")), c.get(qn("w:sz")))
                    for c in el)


idx = 0
for tb in tbs:
    grid = tb.find(qn("w:tblGrid"))
    ncol = len(grid.findall(qn("w:gridCol"))) if grid is not None else 0
    tblPr = tb.find(qn("w:tblPr"))
    tb_b = tblPr.find(qn("w:tblBorders")) if tblPr is not None else None
    trs = tb.findall(qn("w:tr"))
    if ncol < 2:
        idx += 1
        print("== 外框表%d（%d列%d行）tblBorders: %s" % (idx, ncol, len(trs), bdesc(tb_b)))
        continue
    idx += 1
    print("== 内表%d（%d列%d行）tblBorders: %s" % (idx, ncol, len(trs), bdesc(tb_b)))
    for tag, tr in (("表头行", trs[0]), ("首数据行", trs[1] if len(trs) > 1 else trs[0]),
                    ("末行", trs[-1])):
        tc = tr.findall(qn("w:tc"))[0]
        tcPr = tc.find(qn("w:tcPr"))
        print("   %s tcBorders: %s" % (tag, bdesc(tcPr.find(qn("w:tcBorders")) if tcPr is not None else None)))
    # 垂直边框检查
    vert = 0
    for tr in trs:
        for tc in tr.findall(qn("w:tc")):
            tcPr = tc.find(qn("w:tcPr"))
            b = tcPr.find(qn("w:tcBorders")) if tcPr is not None else None
            if b is None:
                continue
            for side in ("left", "right", "insideV"):
                e = b.find(qn("w:" + side))
                if e is not None and e.get(qn("w:val")) not in (None, "nil", "none"):
                    vert += 1
    print("   竖线单元格数:", vert)
