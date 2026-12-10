import copy, sys
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
K1 = int(sys.argv[1]) if len(sys.argv) > 1 else 10
K2 = int(sys.argv[2]) if len(sys.argv) > 2 else 4

d = Document(SRC)
body = d.element.body


def cells(tr):
    return tr.findall(qn("w:tc"))


def ptext(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


def tcPr_of(tc):
    tcPr = tc.find(qn("w:tcPr"))
    if tcPr is None:
        tcPr = OxmlElement("w:tcPr")
        tc.insert(0, tcPr)
    return tcPr


def borders(tc):
    tcPr = tcPr_of(tc)
    bd = tcPr.find(qn("w:tcBorders"))
    if bd is None:
        bd = OxmlElement("w:tcBorders")
        tcPr.insert(0, bd)
    return bd


def set_edge(tr, edge, sz, val="single"):
    for tc in cells(tr):
        bd = borders(tc)
        e = bd.find(qn("w:" + edge))
        if e is None:
            e = OxmlElement("w:" + edge)
            bd.append(e)
        e.set(qn("w:val"), val)
        e.set(qn("w:color"), "000000")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "0")


def mark_header(tr):
    trPr = tr.find(qn("w:trPr"))
    if trPr is None:
        trPr = OxmlElement("w:trPr")
        tr.insert(0, trPr)
    if trPr.find(qn("w:tblHeader")) is None:
        trPr.append(OxmlElement("w:tblHeader"))
    if trPr.find(qn("w:cantSplit")) is None:
        trPr.insert(0, OxmlElement("w:cantSplit"))


def keep_paras(tr):
    """让本行段落后接下一行，避免行被孤立在页底"""
    for tc in cells(tr):
        for p in tc.findall(qn("w:p")):
            pPr = p.find(qn("w:pPr"))
            if pPr is None:
                pPr = OxmlElement("w:pPr")
                p.insert(0, pPr)
            if pPr.find(qn("w:keepNext")) is None:
                pStyle = pPr.find(qn("w:pStyle"))
                idx = 0 if pStyle is None else list(pPr).index(pStyle) + 1
                pPr.insert(idx, OxmlElement("w:keepNext"))


def caption_row(tbl, text, span, width):
    tr = OxmlElement("w:tr")
    trPr = OxmlElement("w:trPr")
    trPr.append(OxmlElement("w:cantSplit"))
    h = OxmlElement("w:trHeight")
    h.set(qn("w:val"), "680")
    h.set(qn("w:hRule"), "atLeast")
    trPr.append(h)
    tr.append(trPr)
    tc = OxmlElement("w:tc")
    tcPr = OxmlElement("w:tcPr")
    w = OxmlElement("w:tcW")
    w.set(qn("w:w"), str(width))
    w.set(qn("w:type"), "dxa")
    tcPr.append(w)
    gs = OxmlElement("w:gridSpan")
    gs.set(qn("w:val"), str(span))
    tcPr.append(gs)
    bd = OxmlElement("w:tcBorders")
    for edge, val, sz in (("top", "single", "12"), ("left", "nil", "0"),
                          ("bottom", "nil", "0"), ("right", "nil", "0")):
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), val)
        e.set(qn("w:color"), "000000")
        e.set(qn("w:sz"), sz)
        e.set(qn("w:space"), "0")
        bd.append(e)
    tcPr.append(bd)
    va = OxmlElement("w:vAlign")
    va.set(qn("w:val"), "bottom")
    tcPr.append(va)
    tc.append(tcPr)
    p = OxmlElement("w:p")
    pPr = OxmlElement("w:pPr")
    pPr.append(OxmlElement("w:keepNext"))
    jc = OxmlElement("w:jc")
    jc.set(qn("w:val"), "center")
    pPr.append(jc)
    rPr = OxmlElement("w:rPr")
    rf = OxmlElement("w:rFonts")
    rf.set(qn("w:eastAsia"), "宋体")
    rf.set(qn("w:hint"), "eastAsia")
    rPr.append(rf)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "21")
    rPr.append(sz)
    pPr.append(rPr)
    p.append(pPr)
    r = OxmlElement("w:r")
    r.append(copy.deepcopy(rPr))
    t = OxmlElement("w:t")
    t.text = text
    r.append(t)
    p.append(r)
    tc.append(p)
    tr.append(tc)
    tblGrid = tbl.find(qn("w:tblGrid"))
    idx = 1 if tblGrid is None else list(tbl).index(tblGrid) + 1
    tbl.insert(idx, tr)
    return tr


def tiny_para(tw=20):
    p = OxmlElement("w:p")
    pPr = OxmlElement("w:pPr")
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), "0")
    sp.set(qn("w:after"), "0")
    sp.set(qn("w:line"), str(tw))
    sp.set(qn("w:lineRule"), "exact")
    pPr.append(sp)
    rPr = OxmlElement("w:rPr")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "2")
    rPr.append(sz)
    pPr.append(rPr)
    p.append(pPr)
    return p


def split(tbl, k, cap_text, suffix, allow_row_split=False):
    trs = tbl.findall(qn("w:tr"))
    header = trs[0]
    cols = len(cells(header))
    width = tcPr_of(cells(header)[0]).find(qn("w:tcW")).get(qn("w:w"))

    part2 = copy.deepcopy(tbl)
    t2 = part2.findall(qn("w:tr"))
    for tr in t2[1:1 + k]:
        part2.remove(tr)
    for tr in trs[k + 1:]:
        tbl.remove(tr)

    if allow_row_split:
        for tr in trs[1:]:
            trPr = tr.find(qn("w:trPr"))
            if trPr is not None:
                cs = trPr.find(qn("w:cantSplit"))
                if cs is not None:
                    trPr.remove(cs)

    set_edge(trs[k], "bottom", 6)          # 前页末端：细线
    set_edge(trs[0], "bottom", 6)          # 表头线 0.75

    caption_row(part2, cap_text + suffix, cols, width)
    h2 = part2.findall(qn("w:tr"))[1]
    mark_header(h2)
    trPr = h2.find(qn("w:trPr"))
    th = OxmlElement("w:trHeight")
    th.set(qn("w:val"), "900")
    th.set(qn("w:hRule"), "atLeast")
    trPr.append(th)
    set_edge(h2, "top", 0, "nil")
    set_edge(h2, "bottom", 6)
    keep_paras(h2)

    tbl.addnext(tiny_para(20))
    p = tbl.getnext()
    p.addnext(part2)
    print("  %s part1=%d 行 part2=%d 行" % (cap_text, k, len(part2.findall(qn("w:tr"))) - 2))


def find_cap(text):
    for p in body.iter(qn("w:p")):
        if ptext(p).strip().startswith(text):
            return p
    raise RuntimeError(text)


tbls = list(body.iter(qn("w:tbl")))


def get_tbl(rows, cols):
    for t in tbls:
        trs = t.findall(qn("w:tr"))
        if len(trs) == rows and len(cells(trs[0])) == cols:
            return t
    raise RuntimeError((rows, cols))


for label, rows, cols, k, cap, allow in (
        ("表2.1", 13, 5, K1, "表2.1  引脚分配", False),
        ("表2.3", 11, 3, K2, "表2.3  主要指标与验证方法", False)):
    if k <= 0:
        print(label, "不拆")
        continue
    t = get_tbl(rows, cols)
    trs = t.findall(qn("w:tr"))
    print(label, "数据行", len(trs) - 1, "| part1 末行", ptext(trs[k])[:20],
          "| part2 首行", ptext(trs[k + 1])[:20])
    split(t, k, cap, "（续）", allow)

d.save(SRC)
print("ok")







