# -*- coding: utf-8 -*-
"""把第2/3章版式框表的“标题行”并入正文单元格，消除 Word 里的空白页。"""
import copy
from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SRC = r"C:\Users\Admin\AppData\Local\Doubao\User Data\Default\DoubaoStorage\Aida\doubao-office\ai-edit\zJz8OUVp9Fc5TFLT3XL0j9IFXEW-1797143420553-ugco9q8a9d.docx"
OUT = r"D:\DWGC\_fmt\merge_fix.docx"


def q(tag):
    return W + tag


def set_borders(tcPr, top="double", bottom="single"):
    for old in tcPr.findall(q("tcBorders")):
        tcPr.remove(old)
    b = etree.SubElement(tcPr, q("tcBorders"))
    specs = [
        ("top", top, "4"),
        ("left", "single", "12"),
        ("bottom", bottom, "4"),
        ("right", "single", "12"),
    ]
    for name, val, sz in specs:
        e = etree.SubElement(b, q(name))
        e.set(q("val"), val)
        e.set(q("sz"), sz)
        e.set(q("space"), "0")
        e.set(q("color"), "auto")
    # tcBorders 必须排在 tcW 之后、shd 之前，简单起见挪到 tcW 后
    tcW = tcPr.find(q("tcW"))
    if tcW is not None:
        tcPr.remove(b)
        tcW.addnext(b)


def add_title_border(p):
    pPr = p.find(q("pPr"))
    if pPr is None:
        pPr = etree.SubElement(p, q("pPr"))
        p.insert(0, pPr)
    for old in pPr.findall(q("pBdr")):
        pPr.remove(old)
    b = etree.Element(q("pBdr"))
    bot = etree.SubElement(b, q("bottom"))
    bot.set(q("val"), "dashSmallGap")
    bot.set(q("sz"), "4")
    bot.set(q("space"), "4")
    bot.set(q("color"), "auto")
    # pBdr 必须排在 pStyle/keepNext/keepLines/pageBreakBefore/widowControl/numPr 之后
    anchor = None
    for tag in ("pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr",
                "widowControl", "numPr", "suppressLineNumbers"):
        el = pPr.find(q(tag))
        if el is not None:
            anchor = el
    if anchor is not None:
        anchor.addnext(b)
    else:
        pPr.insert(0, b)


def merge_table(tbl):
    trs = tbl.findall(q("tr"))
    assert len(trs) == 2, len(trs)
    tc0 = trs[0].find(q("tc"))
    tc1 = trs[1].find(q("tc"))
    title_p = tc0.find(q("p"))
    moved = 0
    for ch in list(tc1):
        if etree.QName(ch).localname in ("p", "tbl"):
            tc0.append(ch)
            moved += 1
    tcPr0 = tc0.find(q("tcPr"))
    set_borders(tcPr0, top="double", bottom="single")
    add_title_border(title_p)
    tbl.remove(trs[1])
    # 行高改回自动，避免整行被撑
    trPr = trs[0].find(q("trPr"))
    if trPr is not None:
        for h in trPr.findall(q("trHeight")):
            trPr.remove(h)
    return moved


def main():
    with open(SRC, "rb") as f:
        data = f.read()
    import zipfile, io, shutil
    zin = zipfile.ZipFile(io.BytesIO(data))
    names = zin.namelist()
    doc = etree.fromstring(zin.read("word/document.xml"))
    body = doc.find(q("body"))
    done = []
    for c in body:
        if etree.QName(c).localname != "tbl":
            continue
        txt = "".join(c.itertext())
        head = txt[:30]
        if head.startswith("2.本课题的任务") or head.startswith("3.完成本课题所需工作条件"):
            n = merge_table(c)
            done.append((head[:12], n))
    print("merged:", done)
    out_xml = etree.tostring(doc, xml_declaration=True, encoding="UTF-8", standalone=True)
    zout = zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        if item.filename == "word/document.xml":
            zout.writestr(item, out_xml)
        else:
            zout.writestr(item, zin.read(item.filename))
    zout.close()
    print("saved", OUT)


main()
