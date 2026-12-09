import copy, io, shutil
from lxml import etree
from docx import Document
from docx.oxml.ns import qn, nsdecls
from docx.oxml import OxmlElement, parse_xml

TPL = r"D:\DWGC\_audit\模板A.docx"
SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
OUT = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"

shutil.copyfile(TPL, OUT)
d = Document(OUT)
src = Document(SRC)
body = d.element.body
ch = list(body)

# ---------- 封面 ----------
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
        text = " " * 2 + val + " " * max(0, pad - 2)
        ts = seg[0].findall(qn("w:t"))
        if not ts:
            t = OxmlElement("w:t")
            seg[0].append(t)
            ts = [t]
        ts[0].text = text
        ts[0].set(qn("xml:space"), "preserve")
        for r in seg[1:]:
            for t in r.findall(qn("w:t")):
                t.text = ""

rebuild_field(ch[7], ["无线体感游戏摇杆系统设计与实现"])
rebuild_field(ch[9], ["物联网工程（3+2）2023-01"])
rebuild_field(ch[10], ["李阳", "2025520957"])
rebuild_field(ch[11], ["刘 昶/ 王阳"])
ts = [t for r in ch[17].findall(qn("w:r")) for t in r.findall(qn("w:t"))]
ts[0].text = "2026 年 12 月 7 日"
for t in ts[1:]:
    t.text = ""

# ---------- 参照节点 ----------
tbl1, tbl2 = ch[45], ch[52]
sect54, sect59, sectbody = ch[54], ch[54 + 5], ch[65]
heading3 = "".join(t.text or "" for t in ch[56].iter(qn("w:t"))).strip()
heading4 = "".join(t.text or "" for t in ch[61].iter(qn("w:t"))).strip()

# ---------- 内容搬运 ----------
CONF = {
    "l2":   dict(before=160, after=120, line=440, jc="left",   ind=0,   sz="28", ea="黑体", bold=True),
    "l3":   dict(before=120, after=60,  line=400, jc="left",   ind=0,   sz="24", ea="黑体", bold=True),
    "body": dict(before=0,   after=0,   line=400, jc="both",   ind=480, sz="24", ea="宋体", bold=False),
    "ref":  dict(before=0,   after=0,   line=400, jc="both",   ind=0,   sz="24", ea="宋体", bold=False),
    "cap":  dict(before=60,  after=40,  line=360, jc="center", ind=0,   sz="21", ea="宋体", bold=False),
}

def p_xml(kind, runs):
    c = CONF[kind]
    ppr = (f'<w:pPr><w:spacing w:before="{c["before"]}" w:after="{c["after"]}" w:line="{c["line"]}" w:lineRule="exact"/>'
           f'<w:ind w:firstLine="{c["ind"]}" w:firstLineChars="{int(c["ind"] / 240 * 100) if c["ind"] else 0}"/>'
           f'<w:jc w:val="{c["jc"]}"/></w:pPr>')
    out = ""
    for text, sup in runs:
        va = '<w:vertAlign w:val="superscript"/>' if sup else ""
        bold = "<w:b/>" if c["bold"] else ""
        esc = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        out += (f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="{c["ea"]}"/>'
                f'{bold}<w:sz w:val="{c["sz"]}"/><w:szCs w:val="{c["sz"]}"/>{va}</w:rPr>'
                f'<w:t xml:space="preserve">{esc}</w:t></w:r>')
    return parse_xml(f'<w:p {nsdecls("w")}>{ppr}{out}</w:p>')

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

def scale_table(t, target=8018):
    grid = t.find(qn("w:tblGrid"))
    cols = grid.findall(qn("w:gridCol"))
    total = sum(int(c.get(qn("w:w"))) for c in cols) or 1
    f = target / total
    for c in cols:
        c.set(qn("w:w"), str(max(1, int(int(c.get(qn("w:w"))) * f))))
    tw = t.find(qn("w:tblPr")).find(qn("w:tblW"))
    if tw is not None:
        tw.set(qn("w:w"), str(target))
        tw.set(qn("w:type"), "dxa")
    for tc in t.iter(qn("w:tc")):
        pr = tc.find(qn("w:tcPr"))
        w = pr.find(qn("w:tcW")) if pr is not None else None
        if w is not None and w.get(qn("w:w")) and w.get(qn("w:type")) != "auto":
            w.set(qn("w:w"), str(max(1, int(int(w.get(qn("w:w"))) * f))))
    return t

def img_para(dr_src):
    blip = [e for e in dr_src.iter() if etree.QName(e).localname == "blip"][0]
    rid = blip.get(RNS)
    blob = src.part.related_parts[rid].blob
    new_rid = d.part.get_or_add_image(io.BytesIO(blob))
    if isinstance(new_rid, tuple):
        new_rid = new_rid[0]
    dr = copy.deepcopy(dr_src)
    bl = [e for e in dr.iter() if etree.QName(e).localname == "blip"][0]
    bl.set(RNS, new_rid)
    x = etree.tostring(dr, encoding="unicode")
    return parse_xml(f'<w:p {nsdecls("w")}><w:pPr><w:spacing w:before="120" w:after="60" w:line="400" w:lineRule="exact"/>'
                     f'<w:jc w:val="center"/></w:pPr><w:r>{x}</w:r></w:p>')

def collect(cell):
    items = []
    for sub in cell:
        ln = etree.QName(sub).localname
        if ln == "p":
            dr = sub.find(".//" + qn("w:drawing"))
            if dr is not None and not runs_of(sub):
                ext = dr.find(".//" + qn("wp:extent"))
                if ext is not None and ext.get("cy") == "254000":   # 标题文本框，跳过
                    continue
                items.append(("img", img_para(dr)))
            else:
                rs = runs_of(sub)
                if rs:
                    items.append(("p", rs, classify(sub)))
        elif ln == "tbl":
            items.append(("tbl", scale_table(copy.deepcopy(sub))))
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

def src_cell(i, row=1):
    tbls = [c for c in src.element.body if c.tag == qn("w:tbl")]
    return tbls[i].findall(qn("w:tr"))[row].findall(qn("w:tc"))[0]

def cell_of(t, row):
    return t.findall(qn("w:tr"))[row].findall(qn("w:tc"))[0]

items1 = collect(src_cell(0))
items2 = collect(src_cell(1))
items3 = collect(src_cell(2))
items4 = collect(src_cell(3))

# ---------- 三个新外框（复制模板 §1 框） ----------
def frame_from(shell, heading, items, ref_mode=False, head_sz="32"):
    t = copy.deepcopy(shell)
    for r in t.findall(qn("w:tr"))[1:]:
        t.remove(r)
    hc = cell_of(t, 0)
    for p in hc.findall(qn("w:p")):
        hc.remove(p)
    esc = heading.replace("&", "&amp;")
    hc.append(parse_xml(
        f'<w:p {nsdecls("w")}><w:pPr><w:spacing w:before="120" w:after="80" w:line="480" w:lineRule="exact"/>'
        f'<w:jc w:val="left"/></w:pPr><w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" '
        f'w:eastAsia="黑体"/><w:b/><w:sz w:val="{head_sz}"/><w:szCs w:val="{head_sz}"/></w:rPr>'
        f'<w:t xml:space="preserve">{esc}</w:t></w:r></w:p>'))
    tr = parse_xml(f'<w:tr {nsdecls("w")}><w:tc><w:tcPr><w:tcW w:w="8234" w:type="dxa"/><w:vAlign w:val="top"/></w:tcPr></w:tc></w:tr>')
    t.append(tr)
    fill_cell(tr.findall(qn("w:tc"))[0], items, ref_mode=ref_mode)
    return t

fill_cell(cell_of(tbl1, 1), items1)
fill_cell(cell_of(tbl2, 1), items2)

frame3 = frame_from(tbl1, heading3, items3, ref_mode=True)
frame4 = frame_from(tbl1, heading4, items4, head_sz="28")

# ---------- 重排正文顺序 ----------
keep = {id(x): x for x in (tbl1, tbl2, frame3, frame4, sect54, sect59, sectbody)}
for x in list(body):
    body.remove(x)

for i in range(19):
    body.append(ch[i])

def make_sect_para():
    p = parse_xml(f'<w:p {nsdecls("w")}><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/></w:pPr></w:p>')
    p.find(qn("w:pPr")).append(copy.deepcopy(sect54.find(qn("w:pPr")).find(qn("w:sectPr"))))
    return p

body.append(make_sect_para())     # 封面节结束
body.append(tbl1)                 # §1
body.append(make_sect_para())
body.append(tbl2)                 # §2
body.append(sect54)               # 原 §2/§3 之间的分节段
body.append(frame3)               # §3
body.append(sect59)
body.append(frame4)               # 指导教师
body.append(sectbody)

d.save(OUT)
print("saved", OUT, "children", len(list(body)))
