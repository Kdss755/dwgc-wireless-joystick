import copy, json, re, shutil, io
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement, parse_xml
from lxml import etree

T = r"D:\DWGC\_audit\tplF.docx"
OUT = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版.docx"
SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版-三线表.docx"
C = json.load(open(r"D:\DWGC\_audit\content.json", encoding="utf-8"))
shutil.copyfile(T, OUT)
d = Document(OUT)
src = Document(SRC)
body = d.element.body

W_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def txt_of(it):
    return "".join(r[0] for r in it.get("runs", []))


# ---------- 封面 ----------
def copy_cover_line(ptc, sp):
    mruns = [r for r in sp.findall(qn("w:r")) if r.findall(qn("w:t"))]
    truns = [r for r in ptc.findall(qn("w:r")) if r.findall(qn("w:t"))]
    if not mruns or not truns:
        return False
    b_tpl = u_tpl = None
    for r in truns:
        pr = r.find(qn("w:rPr"))
        if b_tpl is None and pr is not None and pr.find(qn("w:b")) is not None:
            b_tpl = r
        if u_tpl is None and pr is not None and pr.find(qn("w:u")) is not None:
            u_tpl = r
    for r in truns:
        ptc.remove(r)
    last = ptc.find(qn("w:pPr"))
    for mr in mruns:
        mpr = mr.find(qn("w:rPr"))
        bold = mpr is not None and mpr.find(qn("w:b")) is not None
        tpl = (b_tpl if bold else u_tpl) or (u_tpl or b_tpl)
        nr = copy.deepcopy(tpl)
        for t in nr.findall(qn("w:t")):
            nr.remove(t)
        for br in nr.findall(qn("w:br")):
            nr.remove(br)
        t = OxmlElement("w:t")
        t.text = mr.findall(qn("w:t"))[0].text or ""
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        nr.append(t)
        ptc.append(nr)
    return True


for idx in range(7, 12):
    print("cover", idx, copy_cover_line(d.paragraphs[idx]._p, src.paragraphs[idx]._p))

p17 = d.paragraphs[17]._p
runs = [r for r in p17.findall(qn("w:r")) if r.findall(qn("w:t"))]
for r in runs:
    for t in r.findall(qn("w:t")):
        t.text = ""
t = runs[0].findall(qn("w:t"))[0]
t.text = "2026年12月7日"
t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")

# ---------- 原型 ----------
tc1 = d.tables[0].rows[-1].cells[0]._tc
ps1 = [c for c in tc1 if etree.QName(c).localname == "p"]
A_H = copy.deepcopy(ps1[0])
A_P = copy.deepcopy(ps1[2])
tc2 = d.tables[1].rows[-1].cells[0]._tc
ps2 = [c for c in tc2 if etree.QName(c).localname == "p"]
A_CAP = copy.deepcopy(ps2[3])
A_IMG = copy.deepcopy(ps2[2])
A_TBL = copy.deepcopy([c for c in tc2 if etree.QName(c).localname == "tbl"][0])
tc3 = d.tables[3].rows[-1].cells[0]._tc
ps3 = [c for c in tc3 if etree.QName(c).localname == "p"]
A_REF = copy.deepcopy(ps3[30])
NOTE_TBL = d.tables[2].rows[0].cells[0]._tc


def clear(ptc):
    for ch in list(ptc):
        if etree.QName(ch).localname != "tcPr":
            ptc.remove(ch)


def fill_runs(p, runs):
    rs = list(p.findall(qn("w:r")))
    base = None
    for r in rs:
        if r.find(".//" + qn("w:drawing")) is not None or r.find(".//" + qn("w:pict")) is not None:
            continue
        if r.findall(qn("w:t")):
            base = copy.deepcopy(r)
            break
    for r in rs:
        p.remove(r)
    if base is None:
        base = parse_xml(f'<w:r {W_NS}><w:t/></w:r>')
    for text, sup in runs:
        r = copy.deepcopy(base)
        t = r.find(qn("w:t"))
        if t is None:
            t = OxmlElement("w:t")
            r.append(t)
        t.text = text
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        rPr = r.find(qn("w:rPr"))
        if rPr is None:
            rPr = OxmlElement("w:rPr")
            r.insert(0, rPr)
        va = rPr.find(qn("w:vertAlign"))
        if sup:
            if va is None:
                va = OxmlElement("w:vertAlign")
                rPr.append(va)
            va.set(qn("w:val"), "superscript")
        elif va is not None:
            rPr.remove(va)
        p.append(r)


def para(arch, runs):
    p = copy.deepcopy(arch)
    pPr = p.find(qn("w:pPr"))
    if pPr is not None:
        num = pPr.find(qn("w:numPr"))
        if num is not None:
            pPr.remove(num)
    fill_runs(p, runs)
    return p


def table_from(proto, rows, widths):
    tbl = copy.deepcopy(proto)
    grid = tbl.find(qn("w:tblGrid"))
    for g in grid.findall(qn("w:gridCol")):
        grid.remove(g)
    total = sum(widths)
    tws = [int(6687 * w / total) for w in widths]
    tws[-1] += 6687 - sum(tws)
    for w in tws:
        g = OxmlElement("w:gridCol")
        g.set(qn("w:w"), str(w))
        grid.append(g)
    trs = tbl.findall(qn("w:tr"))
    hdr, bdy, lst = copy.deepcopy(trs[0]), copy.deepcopy(trs[1]), copy.deepcopy(trs[-1])
    for tr in trs:
        tbl.remove(tr)
    ncol = len(widths)
    for ri, row in enumerate(rows):
        if ri == 0:
            tr = copy.deepcopy(hdr)
        elif ri == len(rows) - 1:
            tr = copy.deepcopy(lst)
        else:
            tr = copy.deepcopy(bdy)
        cells = tr.findall(qn("w:tc"))
        pc = copy.deepcopy(cells[0])
        for tc in cells:
            tr.remove(tc)
        for ci in range(ncol):
            tc = copy.deepcopy(pc)
            pr = tc.find(qn("w:tcPr"))
            tcw = pr.find(qn("w:tcW"))
            if tcw is not None:
                tcw.set(qn("w:w"), str(int(4170 * widths[ci] / total)))
                tcw.set(qn("w:type"), "pct")
            span = pr.find(qn("w:gridSpan"))
            if span is not None:
                pr.remove(span)
            ps = tc.findall(qn("w:p"))
            for p in ps[1:]:
                tc.remove(p)
            p0 = ps[0]
            text = row[ci]["text"] if ci < len(row) else ""
            lines = text.split("\n") if text else [""]
            fill_runs(p0, [(lines[0], False)])
            for extra in lines[1:]:
                pn = copy.deepcopy(p0)
                fill_runs(pn, [(extra, False)])
                tc.append(pn)
            for cp_ in tc.iter(qn("w:p")):
                cpp = cp_.find(qn("w:pPr"))
                if cpp is None:
                    continue
                sp_ = cpp.find(qn("w:spacing"))
                if sp_ is not None:
                    sp_.set(qn("w:line"), "240")
                    sp_.set(qn("w:lineRule"), "auto")
            tr.append(tc)
        trPr = tr.find(qn("w:trPr"))
        jc = trPr.find(qn("w:jc")) if trPr is not None else None
        if trPr is not None:
            tr.remove(trPr)
        new = OxmlElement("w:trPr")
        new.append(OxmlElement("w:cantSplit"))
        if ri == 0:
            new.append(OxmlElement("w:tblHeader"))
        if jc is not None:
            new.append(jc)
        tr.insert(0, new)
        if ri < len(rows) - 1:
            for p in tr.iter(qn("w:p")):
                pp = p.find(qn("w:pPr"))
                if pp is None:
                    pp = OxmlElement("w:pPr")
                    p.insert(0, pp)
                if pp.find(qn("w:keepNext")) is None:
                    pp.insert(0, OxmlElement("w:keepNext"))
        tbl.append(tr)
    return tbl


TABLE_W = {"表1.1": [1400, 1750, 1300, 1250, 2100],
           "表2.1": [1350, 1600, 1450, 1300, 2100],
           "表2.2": [1800, 1300, 4700],
           "表2.3": [1800, 2400, 3600],
           "表3.1": [1300, 4600, 1900]}

HEAD_RE = re.compile(r"^(\d+(?:\.\d+)*)\s*[\u4e00-\u9fa5（]")


def is_heading(it):
    if it["t"] not in ("p", "h2", "h3", "cap"):
        return False
    s = txt_of(it).strip()
    return bool(HEAD_RE.match(s)) and len(s) < 45 and not s.endswith("。")


VNS = "{urn:schemas-microsoft-com:vml}"
ONS = "{urn:schemas-microsoft-com:office:office}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


PIC_ID = [900]
from docx.oxml.ns import nsdecls
from docx.oxml import parse_xml


def img_para(item):
    blob = src.part.related_parts[item["rid"]].blob
    rid, _ = d.part.get_or_add_image(io.BytesIO(blob))
    cx = int(13.4 * 360000)
    cy = int(cx * item["cy"] / item["cx"])
    PIC_ID[0] += 1
    n = PIC_ID[0]
    xml = (
        '<w:drawing %s><wp:inline distT="0" distB="0" distL="0" distR="0">'
        '<wp:extent cx="%d" cy="%d"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
        '<wp:docPr id="%d" name="图片 %d"/>'
        '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic><pic:nvPicPr><pic:cNvPr id="%d" name="img%d.png"/><pic:cNvPicPr/></pic:nvPicPr>'
        '<pic:blipFill><a:blip r:embed="%s"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
        '</a:graphicData></a:graphic></wp:inline></w:drawing>'
    ) % (nsdecls("w", "wp", "a", "pic", "r"), cx, cy, n, n, n, n, rid, cx, cy)
    p = copy.deepcopy(A_IMG)
    for ch in list(p):
        if ch.tag != qn("w:pPr"):
            p.remove(ch)
    r = OxmlElement("w:r")
    r.append(parse_xml(xml))
    p.append(r)
    return p


def build(tc, items, refs=False):
    clear(tc)
    last_cap = ""
    for it in items:
        if it["t"] == "img":
            tc.append(img_para(it))
            continue
        text = txt_of(it).strip()
        if it["t"] == "tbl":
            tc.append(table_from(A_TBL, it["rows"], TABLE_W.get(last_cap, [1] * len(it["rows"][0]))))
            continue
        if it["t"] == "cap":
            m = re.match(r"表\s*(\d+\.\d+)", text)
            last_cap = ("表" + m.group(1)) if m else ""
            cp = para(A_CAP, [(text, False)])
            if m:
                pp = cp.find(qn("w:pPr"))
                ps = pp.find(qn("w:pStyle")) if pp is not None else None
                if pp is not None and pp.find(qn("w:keepNext")) is None:
                    if ps is not None:
                        ps.addnext(OxmlElement("w:keepNext"))
                    else:
                        pp.insert(0, OxmlElement("w:keepNext"))
            tc.append(cp)
            continue
        if not text:
            continue
        if is_heading(it):
            tc.append(para(A_H, [(text, False)]))
        elif refs:
            tc.append(para(A_REF, [(text, False)]))
        else:
            tc.append(para(A_P, [tuple(r) for r in it["runs"]]))
    if len(tc) and etree.QName(tc[-1]).localname != "p":
        blank = copy.deepcopy(A_P)
        for r in blank.findall(qn("w:r")):
            blank.remove(r)
        tc.append(blank)


# §1
build(d.tables[0].rows[-1].cells[0]._tc, C["frame0"])
print("sec1 done")
# §2
build(d.tables[1].rows[-1].cells[0]._tc, C["frame1"])
print("sec2 done")
# §3
build(d.tables[3].rows[-1].cells[0]._tc, C["frame2"], refs=False)
print("sec3 done")
# 指导教师
tc5 = d.tables[5].rows[-1].cells[0]._tc
ps5 = [c for c in tc5 if etree.QName(c).localname == "p"]
mine = C["frame3"]
fill_runs(ps5[0], [tuple(r) for r in mine[0]["runs"]])
fill_runs(ps5[1], [tuple(r) for r in mine[1]["runs"]])
print("teacher done")

# 去掉末尾多余空段，避免多出空白页
kids = [c for c in body if etree.QName(c).localname != "sectPr"]
while kids and etree.QName(kids[-1]).localname == "p" and not "".join(
        t.text or "" for t in kids[-1].iter(qn("w:t"))).strip():
    body.remove(kids.pop())

# 末尾补一个 1 磅空段，避免末页被表格顶出空白页
last_tbl = [c for c in body if etree.QName(c).localname == "tbl"][-1]
tail_p = OxmlElement("w:p")
pPr = OxmlElement("w:pPr")
sp = OxmlElement("w:spacing")
sp.set(qn("w:before"), "0")
sp.set(qn("w:after"), "0")
sp.set(qn("w:line"), "20")
sp.set(qn("w:lineRule"), "exact")
pPr.append(sp)
rPr = OxmlElement("w:rPr")
sz = OxmlElement("w:sz")
sz.set(qn("w:val"), "2")
rPr.append(sz)
pPr.append(rPr)
tail_p.append(pPr)
last_tbl.addnext(tail_p)

d.save(OUT)
print("saved", OUT)
