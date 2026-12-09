import copy, io, shutil, pathlib
from lxml import etree
from docx import Document
from docx.oxml.ns import qn, nsdecls
from docx.oxml import OxmlElement, parse_xml

TPL = r"D:\DWGC\_audit\模板A.docx"
SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
BASE = pathlib.Path(r"D:\DWGC\_audit\stage")
BASE.mkdir(exist_ok=True)
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"

def units(s):
    return sum(2 if ord(c) > 127 else 1 for c in s)

def rebuild_field(p, values):
    segs, cur = [], []
    for r in p.findall(qn("w:r")):
        rpr = r.find(qn("w:rPr"))
        if rpr is not None and rpr.find(qn("w:u")) is not None:
            cur.append(r)
        elif cur:
            segs.append(cur)
            cur = []
    if cur:
        segs.append(cur)
    for seg, val in zip(segs, values):
        old = "".join("".join(t.text or "" for t in r.findall(qn("w:t"))) for r in seg)
        pad = max(2, units(old) - units(val))
        text = "  " + val + " " * max(0, pad - 2)
        ts = seg[0].findall(qn("w:t"))
        if not ts:
            t = OxmlElement("w:t")
            seg[0].append(t)
            ts = [t]
        ts[0].text = text
        ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        for r in seg[1:]:
            for t in r.findall(qn("w:t")):
                t.text = ""

CONF = {
    "l2":   dict(before=160, after=120, line=440, jc="left",   ind=0,   sz="28", ea="黑体", bold=True),
    "l3":   dict(before=120, after=60,  line=400, jc="left",   ind=0,   sz="24", ea="黑体", bold=True),
    "body": dict(before=0,   after=0,   line=400, jc="both",   ind=480, sz="24", ea="宋体", bold=False),
    "ref":  dict(before=0,   after=0,   line=400, jc="both",   ind=0,   sz="24", ea="宋体", bold=False),
    "cap":  dict(before=60,  after=40,  line=360, jc="center", ind=0,   sz="21", ea="宋体", bold=False),
}
NSW = nsdecls("w")

def p_xml(kind, runs):
    c = CONF[kind]
    ch_chars = int(c["ind"] / 240 * 100) if c["ind"] else 0
    ppr = (f'<w:pPr><w:spacing w:before="{c["before"]}" w:after="{c["after"]}" w:line="{c["line"]}" w:lineRule="exact"/>'
           f'<w:ind w:firstLine="{c["ind"]}" w:firstLineChars="{ch_chars}"/><w:jc w:val="{c["jc"]}"/></w:pPr>')
    out = ""
    for text, sup in runs:
        va = "<w:vertAlign w:val=\"superscript\"/>" if sup else ""
        bold = "<w:b/>" if c["bold"] else ""
        esc = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        out += (f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="{c["ea"]}"/>'
                f'{bold}<w:sz w:val="{c["sz"]}"/><w:szCs w:val="{c["sz"]}"/>{va}</w:rPr>'
                f'<w:t xml:space="preserve">{esc}</w:t></w:r>')
    return parse_xml(f'<w:p {NSW}>{ppr}{out}</w:p>')

def runs_of(p):
    res = []
    for r in p.findall(qn("w:r")):
        if r.find(qn("w:drawing")) is not None:
            continue
        txt = "".join(t.text or "" for t in r.findall(qn("w:t")))
        if not txt:
            continue
        sup = False
        rpr = r.find(qn("w:rPr"))
        if rpr is not None:
            va = rpr.find(qn("w:vertAlign"))
            sup = va is not None and va.get(qn("w:val")) == "superscript"
        res.append((txt, sup))
    return res

def classify(p):
    sizes, fonts, bold = set(), set(), False
    for r in p.findall(qn("w:r")):
        rpr = r.find(qn("w:rPr"))
        if rpr is None:
            continue
        z = rpr.find(qn("w:sz"))
        if z is not None:
            sizes.add(z.get(qn("w:val")))
        fo = rpr.find(qn("w:rFonts"))
        if fo is not None:
            fonts.add(fo.get(qn("w:eastAsia")))
        b = rpr.find(qn("w:b"))
        if b is not None and (b.get(qn("w:val")) or "1") not in ("0", "false"):
            bold = True
    if "28" in sizes and "黑体" in fonts:
        return "l2"
    if "24" in sizes and "黑体" in fonts and bold:
        return "l3"
    if sizes == {"21"}:
        return "cap"
    return "body"

def scale_table(t, target=7800, minw=1400, repeat_header=True, widths=None):
    tblPr = t.find(qn("w:tblPr"))
    st = tblPr.find(qn("w:tblStyle"))
    if st is not None:
        tblPr.remove(st)
    grid = t.find(qn("w:tblGrid"))
    cols = grid.findall(qn("w:gridCol"))
    n = len(cols)
    if widths and len(widths) == n:
        w = list(widths)
        w[-1] += target - sum(w)
        for c, val in zip(cols, w):
            c.set(qn("w:w"), str(val))
        tw0 = tblPr.find(qn("w:tblW"))
        if tw0 is None:
            tw0 = OxmlElement("w:tblW")
            tblPr.append(tw0)
        tw0.set(qn("w:w"), str(sum(w)))
        tw0.set(qn("w:type"), "dxa")
        lay0 = tblPr.find(qn("w:tblLayout"))
        if lay0 is None:
            lay0 = OxmlElement("w:tblLayout")
            tblPr.append(lay0)
        lay0.set(qn("w:type"), "fixed")
        if tblPr.find(qn("w:jc")) is None:
            jc0 = OxmlElement("w:jc")
            jc0.set(qn("w:val"), "center")
            tblPr.append(jc0)
        ti0 = tblPr.find(qn("w:tblInd"))
        if ti0 is not None:
            ti0.set(qn("w:w"), "0")
        for tr0 in t.findall(qn("w:tr")):
            col0 = 0
            for tc0 in tr0.findall(qn("w:tc")):
                pr0 = tc0.find(qn("w:tcPr"))
                if pr0 is None:
                    pr0 = OxmlElement("w:tcPr")
                    tc0.insert(0, pr0)
                span0 = pr0.find(qn("w:gridSpan"))
                k0 = int(span0.get(qn("w:val"))) if span0 is not None else 1
                cw0 = sum(w[col0:col0 + k0]) if col0 < n else w[-1]
                col0 += k0
                twc0 = pr0.find(qn("w:tcW"))
                if twc0 is None:
                    twc0 = OxmlElement("w:tcW")
                    pr0.insert(0, twc0)
                twc0.set(qn("w:w"), str(cw0))
                twc0.set(qn("w:type"), "dxa")
        rows0 = t.findall(qn("w:tr"))
        if repeat_header and len(rows0) > 1:
            trPr0 = rows0[0].find(qn("w:trPr"))
            if trPr0 is None:
                trPr0 = OxmlElement("w:trPr")
                rows0[0].insert(0, trPr0)
            if trPr0.find(qn("w:tblHeader")) is None:
                trPr0.append(OxmlElement("w:tblHeader"))
        tidy_cells(t)
        return t
    orig = [int(c.get(qn("w:w"))) for c in cols]
    total = sum(orig) or 1
    w = [max(minw, int(o * target / total)) for o in orig]
    fixed = [i for i in range(n) if w[i] <= minw]
    for i in range(n):
        if w[i] <= minw:
            w[i] = minw
    rest = target - minw * len(fixed)
    others = [i for i in range(n) if i not in fixed]
    base = sum(orig[i] for i in others) if others else 1
    for i in others:
        w[i] = max(minw, int(rest * orig[i] / base))
    # 校正总和
    diff = target - sum(w)
    if others:
        w[max(others, key=lambda i: w[i])] += diff
    for c, val in zip(cols, w):
        c.set(qn("w:w"), str(val))
    tw = tblPr.find(qn("w:tblW"))
    if tw is None:
        tw = OxmlElement("w:tblW")
        tblPr.append(tw)
    tw.set(qn("w:w"), str(target))
    tw.set(qn("w:type"), "dxa")
    lay = tblPr.find(qn("w:tblLayout"))
    if lay is None:
        lay = OxmlElement("w:tblLayout")
        tblPr.append(lay)
    lay.set(qn("w:type"), "fixed")
    if tblPr.find(qn("w:jc")) is None:
        jc = OxmlElement("w:jc")
        jc.set(qn("w:val"), "center")
        tblPr.append(jc)
    ti = tblPr.find(qn("w:tblInd"))
    if ti is not None:
        ti.set(qn("w:w"), "0")
    for tr in t.findall(qn("w:tr")):
        cells = tr.findall(qn("w:tc"))
        col = 0
        for tc in cells:
            pr = tc.find(qn("w:tcPr"))
            if pr is None:
                pr = OxmlElement("w:tcPr")
                tc.insert(0, pr)
            span = pr.find(qn("w:gridSpan"))
            k = int(span.get(qn("w:val"))) if span is not None else 1
            cw = sum(w[col:col + k]) if col < n else w[-1]
            col += k
            twc = pr.find(qn("w:tcW"))
            if twc is None:
                twc = OxmlElement("w:tcW")
                pr.insert(0, twc)
            twc.set(qn("w:w"), str(cw))
            twc.set(qn("w:type"), "dxa")
    if repeat_header:
        rows = t.findall(qn("w:tr"))
        if len(rows) > 1:
            for r in rows[:1]:
                trPr = r.find(qn("w:trPr"))
                if trPr is None:
                    trPr = OxmlElement("w:trPr")
                    r.insert(0, trPr)
                if trPr.find(qn("w:tblHeader")) is None:
                    th = OxmlElement("w:tblHeader")
                    trPr.append(th)
    return t

WIDTHS = [
    [1400, 1750, 1300, 1250, 2100],   # 表1.1 现有方案对比
    [1400, 1400, 1550, 1400, 2050],   # 表2.1 引脚分配
    [1800, 1300, 4700],               # 表2.2 上行数据帧
    [2000, 2600, 3200],               # 表2.3 指标与验证
    [1300, 4600, 1900],               # 表3.1 工作条件
]
IMG_MAX = [4150000, 5050000]   # 图2.1 缩到约 11.5 cm 宽，避免被单元格底部裁掉
TCNT = [0]
IMGN = [0]


def tidy_cells(t, line=240):
    tblPr = t.find(qn("w:tblPr"))
    mar = tblPr.find(qn("w:tblCellMar"))
    if mar is None:
        mar = OxmlElement("w:tblCellMar")
        tblPr.append(mar)
    for side, val in (("left", 60), ("right", 60), ("top", 30), ("bottom", 60)):
        el = mar.find(qn(f"w:{side}"))
        if el is None:
            el = OxmlElement(f"w:{side}")
            mar.append(el)
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
    for tr in t.findall(qn("w:tr")):
        trPr = tr.find(qn("w:trPr"))
        if trPr is None:
            trPr = OxmlElement("w:trPr")
            tr.insert(0, trPr)
        if trPr.find(qn("w:cantSplit")) is not None:
            trPr.remove(trPr.find(qn("w:cantSplit")))
    for p in t.iter(qn("w:p")):
        pPr = p.find(qn("w:pPr"))
        if pPr is None:
            pPr = OxmlElement("w:pPr")
            p.insert(0, pPr)
        sp = pPr.find(qn("w:spacing"))
        if sp is None:
            sp = OxmlElement("w:spacing")
            pPr.append(sp)
        sp.set(qn("w:line"), str(line))
        sp.set(qn("w:lineRule"), "auto")
        ind = pPr.find(qn("w:ind"))
        if ind is not None:
            for k in list(ind.attrib):
                del ind.attrib[k]


TBLPR_ORDER = ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
               "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders",
               "shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription"]
TCPR_ORDER = ["cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd", "noWrap",
              "tcMar", "textDirection", "tcFitText", "vAlign", "hideMark"]


def order_children(el, order):
    kids = list(el)
    rank = {}
    for i, name in enumerate(order):
        rank[name] = i
    kids.sort(key=lambda e: rank.get(etree.QName(e).localname, 99))
    for k in kids:
        el.remove(k)
    for k in kids:
        el.append(k)


def three_line(t):
    """顶线、底线 1.5 磅，表头下栏线 0.75 磅，无竖线。"""
    tblPr = t.find(qn("w:tblPr"))
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    tb = OxmlElement("w:tblBorders")
    for side in ("top", "bottom"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "12")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "auto")
        tb.append(el)
    for side in ("left", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "none")
        el.set(qn("w:sz"), "0")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "auto")
        tb.append(el)
    tblPr.insert(0, tb)

    rows = t.findall(qn("w:tr"))
    for ri, tr in enumerate(rows):
        first, last = ri == 0, ri == len(rows) - 1
        for tc in tr.findall(qn("w:tc")):
            pr = tc.find(qn("w:tcPr"))
            if pr is None:
                pr = OxmlElement("w:tcPr")
                tc.insert(0, pr)
            oldb = pr.find(qn("w:tcBorders"))
            if oldb is not None:
                pr.remove(oldb)
            if not first:
                order_children(pr, TCPR_ORDER)
                continue
            cb = OxmlElement("w:tcBorders")
            def put(side, val, sz):
                el = OxmlElement(f"w:{side}")
                el.set(qn("w:val"), val)
                el.set(qn("w:sz"), str(sz))
                el.set(qn("w:space"), "0")
                el.set(qn("w:color"), "auto")
                cb.append(el)
            put("bottom", "single", 6)
            for r in tc.iter(qn("w:r")):
                rPr = r.find(qn("w:rPr"))
                if rPr is None:
                    rPr = OxmlElement("w:rPr")
                    r.insert(0, rPr)
                if rPr.find(qn("w:b")) is None:
                    rPr.append(OxmlElement("w:b"))
            pr.insert(0, cb)
            order_children(pr, TCPR_ORDER)
    order_children(tblPr, TBLPR_ORDER)
    return t


def collect(cell, src, d, mode="html"):
    items = []
    for sub in cell:
        ln = etree.QName(sub).localname
        if ln == "p":
            dr = sub.find(".//" + qn("w:drawing"))
            if dr is not None and not runs_of(sub):
                ext = dr.find(".//" + qn("wp:extent"))
                if ext is not None and ext.get("cy") == "254000":
                    continue
                if mode == "noimg":
                    continue
                blip = [e for e in dr.iter() if etree.QName(e).localname == "blip"][0]
                rid = blip.get(RNS)
                blob = src.part.related_parts[rid].blob
                new_rid = d.part.get_or_add_image(io.BytesIO(blob))
                if isinstance(new_rid, tuple):
                    new_rid = new_rid[0]
                dr2 = copy.deepcopy(dr)
                root = dr2.find(".//" + qn("wp:anchor"))
                if root is not None:
                    root.tag = qn("wp:inline")
                    for k in list(root.attrib):
                        del root.attrib[k]
                    root.set("distT", "0")
                    root.set("distB", "0")
                    root.set("distL", "0")
                    root.set("distR", "0")
                    for ch2 in list(root):
                        if etree.QName(ch2).localname in (
                                "positionH", "positionV", "simplePos", "wrapNone",
                                "wrapSquare", "wrapTight", "wrapThrough",
                                "wrapTopAndBottom", "anchorLock"):
                            root.remove(ch2)
                bl = [e for e in dr2.iter() if etree.QName(e).localname == "blip"][0]
                bl.set(RNS, new_rid)
                ext = dr2.find(".//" + qn("wp:extent"))
                maxcx = IMG_MAX[IMGN[0]] if IMGN[0] < len(IMG_MAX) else 5050000
                try:
                    cx, cy = int(ext.get("cx")), int(ext.get("cy"))
                    if cx > maxcx:
                        ext.set("cx", str(maxcx))
                        ext.set("cy", str(int(cy * maxcx / cx)))
                except Exception:
                    pass
                x = etree.tostring(dr2, encoding="unicode")
                pbb = ""
                IMGN[0] += 1
                items.append(("img", parse_xml(
                    f'<w:p {NSW}><w:pPr>{pbb}<w:keepNext/><w:spacing w:before="120" w:after="60" w:line="240" w:lineRule="auto"/>'
                    f'<w:jc w:val="center"/></w:pPr><w:r>{x}</w:r></w:p>')))
            else:
                rs = runs_of(sub)
                if rs:
                    items.append(("p", rs, classify(sub)))
        elif ln == "tbl":
            i = TCNT[0]
            TCNT[0] += 1
            ws = WIDTHS[i] if i < len(WIDTHS) else None
            items.append(("tbl", three_line(scale_table(copy.deepcopy(sub), widths=ws))))
    return items

def fill_cell(tc, items, ref_mode=False):
    for p in tc.findall(qn("w:p")):
        tc.remove(p)
    in_refs = False
    for it in items:
        if it[0] == "tbl":
            tc.append(it[1])
        elif it[0] == "img":
            tc.append(it[1])
        else:
            rs, cls = it[1], it[2]
            if cls == "l2" and "参考文献" in "".join(t for t, _ in rs):
                in_refs = True
            kind = "ref" if (ref_mode and in_refs and cls == "body") else cls
            tc.append(p_xml(kind, rs))
    last = [c for c in tc if etree.QName(c).localname != "tcPr"]
    if not last or etree.QName(last[-1]).localname == "tbl":
        tc.append(parse_xml(f'<w:p {NSW}><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/></w:pPr></w:p>'))

def src_cell(src, i, row=1):
    tbls = [c for c in src.element.body if c.tag == qn("w:tbl")]
    return tbls[i].findall(qn("w:tr"))[row].findall(qn("w:tc"))[0]

def cell_of(t, row):
    return t.findall(qn("w:tr"))[row].findall(qn("w:tc"))[0]

def build(stage, mode="html"):
    out = BASE / f"{stage}.docx"
    shutil.copyfile(TPL, out)
    d = Document(str(out))
    src = Document(SRC)
    body = d.element.body
    ch = list(body)
    TCNT[0] = 0
    IMGN[0] = 0
    rebuild_field(ch[7], ["无线体感游戏摇杆系统设计与实现"])
    rebuild_field(ch[9], ["物联网工程（3+2）2023-01"])
    rebuild_field(ch[10], ["李阳", "2025520957"])
    rebuild_field(ch[11], ["刘 昶/ 王阳"])
    ts = [t for r in ch[17].findall(qn("w:r")) for t in r.findall(qn("w:t"))]
    ts[0].text = "2026 年 12 月 7 日"
    for t in ts[1:]:
        t.text = ""
    if stage == "s1":
        d.save(str(out)); return out

    for i in list(range(19, 44)) + [44, 46, 47, 48, 49, 50, 51, 53, 55, 56, 57, 58, 60, 61, 62, 63, 64]:
        body.remove(ch[i])
    if stage == "s2":
        d.save(str(out)); return out

    tbl1, tbl2 = ch[45], ch[52]
    sect54, sect59, sectbody = ch[54], ch[59], ch[65]
    heading3 = "".join(t.text or "" for t in ch[56].iter(qn("w:t"))).strip()
    heading4 = "".join(t.text or "" for t in ch[61].iter(qn("w:t"))).strip()

    fill_cell(cell_of(tbl1, 1), collect(src_cell(src, 0), src, d, mode))
    fill_cell(cell_of(tbl2, 1), collect(src_cell(src, 1), src, d, mode))
    if stage == "s3":
        d.save(str(out)); return out

    def frame_from(shell, heading, items, ref_mode=False, head_sz="32"):
        t = copy.deepcopy(shell)
        for r in t.findall(qn("w:tr"))[1:]:
            t.remove(r)
        hc = cell_of(t, 0)
        for p in hc.findall(qn("w:p")):
            hc.remove(p)
        hc.append(parse_xml(
            f'<w:p {NSW}><w:pPr><w:spacing w:before="120" w:after="80" w:line="480" w:lineRule="exact"/>'
            f'<w:jc w:val="left"/></w:pPr><w:r><w:rPr><w:rFonts w:ascii="Times New Roman" '
            f'w:hAnsi="Times New Roman" w:eastAsia="黑体"/><w:b/><w:sz w:val="{head_sz}"/>'
            f'<w:szCs w:val="{head_sz}"/></w:rPr><w:t xml:space="preserve">{heading}</w:t></w:r></w:p>'))
        tr = parse_xml(f'<w:tr {NSW}><w:tc><w:tcPr><w:tcW w:w="8234" w:type="dxa"/>'
                       f'<w:vAlign w:val="top"/></w:tcPr></w:tc></w:tr>')
        t.append(tr)
        fill_cell(tr.findall(qn("w:tc"))[0], items, ref_mode=ref_mode)
        return t

    frame3 = frame_from(tbl1, heading3, collect(src_cell(src, 2), src, d, mode), ref_mode=True)
    frame4 = frame_from(tbl1, heading4, collect(src_cell(src, 3), src, d, mode), head_sz="28")
    if stage == "s4":
        d.save(str(out)); return out

    for x in list(body):
        body.remove(x)
    for i in range(19):
        body.append(ch[i])

    def make_sect_para():
        p = parse_xml(f'<w:p {NSW}><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/></w:pPr></w:p>')
        p.find(qn("w:pPr")).append(copy.deepcopy(sect54.find(qn("w:pPr")).find(qn("w:sectPr"))))
        return p

    body.append(make_sect_para())
    body.append(tbl1)
    body.append(make_sect_para())
    body.append(tbl2)
    body.append(sect54)
    body.append(frame3)
    body.append(sect59)
    body.append(frame4)
    body.append(sectbody)
    d.save(str(out))
    return out

if __name__ == "__main__":
    for st in ("s1", "s2", "s3", "s4", "s5"):
        print("built", build(st))
