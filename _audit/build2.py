import copy, pathlib, shutil, re
from lxml import etree
from docx import Document
from docx.oxml.ns import qn, nsdecls
from docx.oxml import OxmlElement, parse_xml

TPL = r"D:\DWGC\_audit\模板A.docx"
SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
OUT = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx"
WNS = nsdecls("w", "r", "wp", "a", "pic")

shutil.copyfile(TPL, OUT)
d = Document(OUT)
src = Document(SRC)
body = d.element.body
ch = list(body)

# ============ 1. 封面 ============
def units(s):
    return sum(2 if ord(c) > 127 else 1 for c in s)

def rebuild_field(p, new_values):
    segs, cur = [], []
    for r in p.findall(qn("w:r")):
        rpr = r.find(qn("w:rPr"))
        is_u = rpr is not None and rpr.find(qn("w:u")) is not None
        if is_u:
            cur.append(r)
        elif cur:
            segs.append(cur)
            cur = []
    if cur:
        segs.append(cur)
    for seg, val in zip(segs, new_values):
        old = "".join("".join(t.text or "" for t in r.findall(qn("w:t"))) for r in seg)
        pad = max(2, units(old) - units(val))
        text = " " * min(2, pad) + val + " " * max(0, pad - 2)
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

# ============ 2. 删除模板空白段/旧标题/旧表 ============
for i in list(range(19, 44)) + [44, 46, 47, 48, 49, 50, 51, 53, 55, 56, 57, 58, 60, 61, 62, 63, 64]:
    body.remove(ch[i])

tbl1 = ch[45]
tbl2 = ch[52]
sect54 = ch[54]
sect59 = ch[59]
sectbody = ch[65]

# ============ 3. 内容搬运 ============
CONT = dict(
    l2=dict(before=160, after=120, line=440, jc="left"),
    l3=dict(before=120, after=60, line=400, jc="left"),
    body=dict(before=0, after=0, line=400, jc="both", ind=480),
    ref=dict(before=0, after=0, line=400, jc="both", ind=0),
    cap=dict(before=60, after=40, line=360, jc="center", ind=0),
)

def p_xml(kind, runs, ind=None):
    c = CONT[kind]
    first = ind if ind is not None else c.get("ind", 0)
    ppr = (f'<w:pPr><w:spacing w:before="{c["before"]}" w:after="{c["after"]}" '
           f'w:line="{c["line"]}" w:lineRule="exact"/>'
           f'<w:ind w:firstLine="{first}" w:firstLineChars="{int(first/240*100)}"/>'
           f'<w:jc w:val="{c["jc"]}"/></w:pPr>')
    body_runs = ""
    for text, sup in runs:
        ea = "黑体" if kind in ("l2", "l3") else "宋体"
        sz = {"l2": "28", "l3": "24", "body": "24", "ref": "24", "cap": "21"}[kind]
        bold = "<w:b/>" if kind in ("l2", "l3") or (sup is None and False) else ""
        va = '<w:vertAlign w:val="superscript"/>' if sup else ""
        body_runs += (f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" '
                      f'w:eastAsia="{ea}"/>{bold}<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>{va}</w:rPr>'
                      f'<w:t xml:space="preserve">{text}</w:t></w:r>')
    return parse_xml(f'<w:p {nsdecls("w")}>{ppr}{body_runs}</w:p>')

def run_parts(p):
    out = []
    for r in p.findall(qn("w:r")):
        if r.find(qn("w:drawing")) is not None:
            continue
        txt = "".join(t.text or "" for t in r.findall(qn("w:t")))
        if not txt:
            continue
        rpr = r.find(qn("w:rPr"))
        sup = False
        if rpr is not None:
            va = rpr.find(qn("w:vertAlign"))
            sup = va is not None and va.get(qn("w:val")) == "superscript"
        out.append((txt, sup))
    return out

def is_heading(p, sizes, fonts, bold):
    return False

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
    total = sum(int(c.get(qn("w:w"))) for c in cols)
    f = target / total
    for c in cols:
        c.set(qn("w:w"), str(int(int(c.get(qn("w:w"))) * f)))
    tblW = t.find(qn("w:tblPr")).find(qn("w:tblW"))
    if tblW is not None:
        tblW.set(qn("w:w"), str(target))
        tblW.set(qn("w:type"), "dxa")
    for tc in t.iter(qn("w:tc")):
        pr = tc.find(qn("w:tcPr"))
        w = pr.find(qn("w:tcW")) if pr is not None else None
        if w is not None and w.get(qn("w:w")):
            w.set(qn("w:w"), str(int(int(w.get(qn("w:w"))) * f)))
            w.set(qn("w:type"), "dxa")
    return t

def fill_cell(tc, items, ref_mode=False):
    for p in tc.findall(qn("w:p")):
        tc.remove(p)
    after_heading = False
    for it in items:
        kind = it[0]
        if kind == "tbl":
            tc.append(scale_table(it[1]))
        elif kind == "img":
            tc.append(it[1])
        else:
            parts, cls = it[1], it[2]
            if cls == "l2" and "参考文献" in "".join(t for t, _ in parts):
                after_heading = True
            k = "ref" if (ref_mode and after_heading and cls == "body") else cls
            tc.append(p_xml(k, parts))

def collect(cell):
    items = []
    for sub in cell:
        ln = etree.QName(sub).localname
        if ln == "p":
            if sub.find(".//" + qn("w:drawing")) is not None and not run_parts(sub):
                items.append(("img", sub))
            else:
                parts = run_parts(sub)
                if not parts:
                    continue
                items.append(("p", parts, classify(sub)))
        elif ln == "tbl":
            items.append(("tbl", copy.deepcopy(sub)))
    return items

def src_cell(tbl_index, row=1):
    tbls = [c for c in src.element.body if c.tag == qn("w:tbl")]
    return tbls[tbl_index].findall(qn("w:tr"))[row].findall(qn("w:tc"))[0]

# 图片：把源里的图片搬进新文档
items1 = collect(src_cell(0))
items2 = collect(src_cell(1))
items3 = collect(src_cell(2), )
items4 = collect(src_cell(3))

def fix_images(items):
    out = []
    for it in items:
        if it[0] != "img":
            out.append(it)
            continue
        p = it[1]
        run = [r for r in p.findall(qn("w:r")) if r.find(qn("w:drawing")) is not None][0]
        dr = run.find(qn("w:drawing"))
        blip = [e for e in dr.iter() if etree.QName(e).localname == "blip"][0]
        rid = blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
        blob = src.part.related_parts[rid].blob
        new_rid, _img = d.part.get_or_add_image(io.BytesIO(blob)) if False else (None, None)
        out.append((dr, blob))
    return out

# 由于 get_or_add_image 返回形式不一致，直接使用 ImagePart 手动添加
import io
from docx.image.image import Image

def add_image(blob, dr_src):
    img = Image.from_blob(blob)
    rid, image_part = d.part.get_or_add_image(io.BytesIO(blob))
    dr = copy.deepcopy(dr_src)
    bl = [e for e in dr.iter() if etree.QName(e).localname == "blip"][0]
    bl.set("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed", rid)
    return parse_xml(f'<w:p {nsdecls("w")}>{etree.tostring(dr, encoding="unicode")}</w:p>'.replace('<w:drawing', '<w:r><w:drawing').replace('</w:drawing>', '</w:drawing></w:r>'))

def to_para(dr):
    return parse_xml(f'<w:p {nsdecls("w")}><w:pPr><w:spacing w:before="60" w:after="40" w:line="400" w:lineRule="exact"/><w:jc w:val="center"/></w:pPr>'
                     + etree.tostring(dr, encoding="unicode") + '</w:p>')

def prep_images(items):
    res = []
    for it in items:
        if it[0] == "img":
            p = it[1]
            run = [r for r in p.findall(qn("w:r")) if r.find(qn("w:drawing")) is not None][0]
            dr = run.find(qn("w:drawing"))
            blip = [e for e in dr.iter() if etree.QName(e).localname == "blip"][0]
            rid = blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
            blob = src.part.related_parts[rid].blob
            new_rid, _ = d.part.get_or_add_image(io.BytesIO(blob))
            dr2 = copy.deepcopy(dr)
            bl2 = [e for e in dr2.iter() if etree.QName(e).localname == "blip"][0]
            bl2.set("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed", new_rid)
            res.append(("img", to_para(dr2)))
        else:
            res.append(it)
    return res

itemsp1 = prep_images(items1)
itemsp2 = prep_images(items2)
itemsp3 = prep_images(items3)
itemsp4 = prep_images(items4)

# ============ 4. 组装正文 ============
def cell_of(tbl, row):
    return tbl.findall(qn("w:tr"))[row].findall(qn("w:tc"))[0]

# §1 / §2 使用模板原框
fill_cell(cell_of(tbl1, 1), itemsp1)
fill_cell(cell_of(tbl2, 1), itemsp2)

shell = copy.deepcopy(tbl1)

def build_frame(heading_text, items, ref_mode=False):
    t = copy.deepcopy(tbl1)
    for r in t.findall(qn("w:tr"))[1:]:
        t.remove(r)
    head_cell = cell_of(t, 0)
    for p in head_cell.findall(qn("w:p")):
        head_cell.remove(p)
    tps = run_parts(src_cell(2, 0).findall(qn("w:p"))[1]) if False else None
    # 标题行：沿用模板大节标题格式
    head_cell.append(parse_xml(
        f'<w:p {nsdecls("w")}><w:pPr><w:spacing w:before="120" w:after="80" w:line="480" w:lineRule="exact"/>'
        f'<w:jc w:val="left"/></w:pPr>'
        f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="黑体"/>'
        f'<w:b/><w:sz w:val="32"/><w:szCs w:val="32"/></w:rPr><w:t xml:space="preserve">{heading_text}</w:t></w:r></w:p>'))
    tr = parse_xml(f'<w:tr {nsdecls("w")}><w:tc><w:tcPr><w:tcW w:w="8234" w:type="dxa"/><w:vAlign w:val="top"/></w:tcPr></w:tc></w:tr>')
    t.append(tr)
    fill_cell(tr.findall(qn("w:tc"))[0], items, ref_mode=ref_mode)
    return t

heading3 = "".join(t.text or "" for t in ch[56].iter(qn("w:t"))).strip()
heading4 = "".join(t.text or "" for t in ch[61].iter(qn("w:t"))).strip()

frame3 = build_frame(heading3, itemsp3, ref_mode=True)
frame4 = build_frame(heading4, itemsp4)

# 安插顺序：cover ... sectA, tbl1, sectB, tbl2, sect54, frame3, sect59, frame4, sectbody
def make_sect_para(tmpl_sect):
    p = parse_xml(f'<w:p {nsdecls("w")}><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/></w:pPr></w:p>')
    p.find(qn("w:pPr")).append(copy.deepcopy(tmpl_sect))
    return p

sectA = make_sect_para(sect54.find(qn("w:pPr")).find(qn("w:sectPr")))
sectB = make_sect_para(sect54.find(qn("w:pPr")).find(qn("w:sectPr")))

cover_last = ch[18]
cover_last.addnext(sectA)
sectA.addnext(tbl1)
tbl1.addnext(sectB)
sectB.addnext(tbl2)
tbl2.addnext(frame3)   # 注意 sect54 已在 tbl2 之后，先插入 frame3 再调整
# sect54 目前在 tbl2 之后；把 frame3 放到 sect54 之后
sect54.addnext(frame3)
tbl2.addnext(sect54)
# 现在顺序 tbl2 -> sect54 -> frame3
frame3.addnext(frame4)   # sect59 原来在 §3 之后，已被移除次序位置不确定，简化：忽略 sect59
d.save(OUT)
print("stage saved; children", len(list(body)))
