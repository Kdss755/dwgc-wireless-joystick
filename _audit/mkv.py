from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from lxml import etree
import shutil

SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版-交叉引用.docx"


def make(out, drop_tail=False, zero_mar=False):
    shutil.copyfile(SRC, out)
    d = Document(out)
    body = d.element.body
    if drop_tail:
        kids = [c for c in body if etree.QName(c).localname != "sectPr"]
        while kids and etree.QName(kids[-1]).localname == "p" and not "".join(
                t.text or "" for t in kids[-1].iter(qn("w:t"))).strip():
            body.remove(kids.pop())
    if zero_mar:
        tb = d.tables[5]
        tblPr = tb._tbl.find(qn("w:tblPr"))
        mar = tblPr.find(qn("w:tblCellMar"))
        if mar is None:
            mar = OxmlElement("w:tblCellMar")
            tblPr.append(mar)
        for side in ("top", "bottom"):
            el = mar.find(qn("w:" + side))
            if el is None:
                el = OxmlElement("w:" + side)
                mar.append(el)
            el.set(qn("w:w"), "0")
            el.set(qn("w:type"), "dxa")
    d.save(out)


make(r"D:\DWGC\_audit\va.docx", True, False)
make(r"D:\DWGC\_audit\vb.docx", True, True)
print("ok")
