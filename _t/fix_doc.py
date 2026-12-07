# -*- coding: utf-8 -*-
"""三线表 + 表内字体与正文一致 + 引文可跳转 + 封面去表格"""
import re, copy, os, shutil
import docx
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

SRC = r"d:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
BAK = r"d:\DWGC\_backup\李阳-2025520957-项目可行性报告_修订版_改封面三线表引文前_20261207.docx"

def q(tag):
    return qn(tag)

doc = docx.Document(SRC)
body = doc.element.body

# ---------- 1. 三线表 ----------
def three_line(tbl):
    tblPr = tbl.tblPr
    tblW = tblPr.find(q('w:tblW'))
    jc = tblPr.find(q('w:jc'))
    for ch in list(tblPr):
        tblPr.remove(ch)
    if tblW is None:
        tblW = OxmlElement('w:tblW'); tblW.set(q('w:w'), '9070'); tblW.set(q('w:type'), 'dxa')
    tblPr.append(tblW)
    if jc is None:
        jc = OxmlElement('w:jc'); jc.set(q('w:val'), 'center')
    tblPr.append(jc)
    bd = OxmlElement('w:tblBorders')
    for edge, sz in (('top', 12), ('left', 0), ('bottom', 12), ('right', 0), ('insideH', 0), ('insideV', 0)):
        e = OxmlElement('w:' + edge)
        if sz:
            e.set(q('w:val'), 'single'); e.set(q('w:sz'), str(sz))
            e.set(q('w:space'), '0'); e.set(q('w:color'), '000000')
        else:
            e.set(q('w:val'), 'none'); e.set(q('w:sz'), '0')
            e.set(q('w:space'), '0'); e.set(q('w:color'), 'auto')
        bd.append(e)
    tblPr.append(bd)
    lay = OxmlElement('w:tblLayout'); lay.set(q('w:type'), 'fixed'); tblPr.append(lay)
    mar = OxmlElement('w:tblCellMar')
    for side, v in (('top', '45'), ('left', '108'), ('bottom', '45'), ('right', '108')):
        e = OxmlElement('w:' + side); e.set(q('w:w'), v); e.set(q('w:type'), 'dxa'); mar.append(e)
    tblPr.append(mar)

    rows = tbl.findall(q('w:tr'))
    for ri, tr in enumerate(rows):
        for pre in tr.findall(q('w:tblPrEx')):
            tr.remove(pre)
        trPr = tr.find(q('w:trPr'))
        if trPr is not None:
            th = trPr.find(q('w:trHeight'))
            if th is not None and th.get(q('w:hRule')) == 'exact':
                th.set(q('w:hRule'), 'atLeast')
        if ri == 0:
            if trPr is None:
                trPr = OxmlElement('w:trPr'); tr.insert(0, trPr)
            if trPr.find(q('w:tblHeader')) is None:
                trPr.append(OxmlElement('w:tblHeader'))
        for tc in tr.findall(q('w:tc')):
            tcPr = tc.find(q('w:tcPr'))
            if tcPr is None:
                tcPr = OxmlElement('w:tcPr'); tc.insert(0, tcPr)
            for b in tcPr.findall(q('w:tcBorders')):
                tcPr.remove(b)
            if ri == 0:
                tcb = OxmlElement('w:tcBorders')
                e = OxmlElement('w:bottom')
                e.set(q('w:val'), 'single'); e.set(q('w:sz'), '6')
                e.set(q('w:space'), '0'); e.set(q('w:color'), '000000')
                tcb.append(e)
                tcW = tcPr.find(q('w:tcW'))
                if tcW is not None:
                    tcW.addnext(tcb)
                else:
                    tcPr.insert(0, tcb)


def cell_run_font(tbl, size_hp=24):
    seen = set()
    for tr in tbl.findall(q('w:tr')):
        for tc in tr.findall(q('w:tc')):
            if id(tc) in seen:
                continue
            seen.add(id(tc))
            for p in tc.findall(q('w:p')):
                for r in p.findall(q('w:r')):
                    old = r.find(q('w:rPr'))
                    bold = False
                    if old is not None:
                        ob = old.find(q('w:b'))
                        if ob is not None:
                            v = ob.get(q('w:val'))
                            bold = v not in ('0', 'false')
                    rPr = OxmlElement('w:rPr')
                    rf = OxmlElement('w:rFonts')
                    rf.set(q('w:ascii'), 'Times New Roman')
                    rf.set(q('w:hAnsi'), 'Times New Roman')
                    rf.set(q('w:eastAsia'), '宋体')
                    rPr.append(rf)
                    b = OxmlElement('w:b'); b.set(q('w:val'), '1' if bold else '0'); rPr.append(b)
                    c = OxmlElement('w:color'); c.set(q('w:val'), '000000'); rPr.append(c)
                    sz = OxmlElement('w:sz'); sz.set(q('w:val'), str(size_hp)); rPr.append(sz)
                    szcs = OxmlElement('w:szCs'); szcs.set(q('w:val'), str(size_hp)); rPr.append(szcs)
                    if old is not None:
                        r.replace(old, rPr)
                    else:
                        r.insert(0, rPr)


# 数据表：表1.1 / 2.1 / 2.2 / 2.3 / 3.1（doc.tables 第 1..5 个）
data_tables = list(doc.tables)[1:6]
for t in data_tables:
    three_line(t)
    cell_run_font(t)

# 表题、图注字号改为小四（24 half-point）
cap_pat = re.compile(r'^[图表]\s?\d')
cap_count = 0
for p in body.iter(q('w:p')):
    txt = ''.join(t.text or '' for t in p.iter(q('w:t')))
    if not cap_pat.match(txt):
        continue
    for r in p.findall(q('w:r')):
        old = r.find(q('w:rPr'))
        bold = False
        if old is not None:
            ob = old.find(q('w:b'))
            if ob is not None:
                bold = ob.get(q('w:val')) not in ('0', 'false')
        rPr = OxmlElement('w:rPr')
        rf = OxmlElement('w:rFonts')
        rf.set(q('w:ascii'), 'Times New Roman')
        rf.set(q('w:hAnsi'), 'Times New Roman')
        rf.set(q('w:eastAsia'), '宋体')
        rPr.append(rf)
        b = OxmlElement('w:b'); b.set(q('w:val'), '1' if bold else '0'); rPr.append(b)
        c = OxmlElement('w:color'); c.set(q('w:val'), '000000'); rPr.append(c)
        sz = OxmlElement('w:sz'); sz.set(q('w:val'), '24'); rPr.append(sz)
        szcs = OxmlElement('w:szCs'); szcs.set(q('w:val'), '24'); rPr.append(szcs)
        if old is not None:
            r.replace(old, rPr)
        else:
            r.insert(0, rPr)
    cap_count += 1

print("captions resized:", cap_count)

# ---------- 2. 参考文献书签 ----------
ref_pat = re.compile(r'^\[(\d{1,2})\]\s+\S')
ref_paras = {}
for p in body.iter(q('w:p')):
    txt = ''.join(t.text or '' for t in p.iter(q('w:t')))
    m = ref_pat.match(txt)
    if m and len(txt) > 40 and re.search(r'\[(J|C|M|D)\]', txt):
        ref_paras[int(m.group(1))] = p
print("ref paragraphs:", sorted(ref_paras))

used_ids = []
for bs in body.iter(q('w:bookmarkStart')):
    v = bs.get(q('w:id'))
    if v and v.isdigit():
        used_ids.append(int(v))
next_id = max(used_ids + [0]) + 1

existing_names = {bs.get(q('w:name')) for bs in body.iter(q('w:bookmarkStart'))}
bm_name = {}
for n in sorted(ref_paras):
    name = 'Ref%d' % n
    while name in existing_names:
        name = '_' + name
    existing_names.add(name)
    bm_name[n] = name
    p = ref_paras[n]
    bs = OxmlElement('w:bookmarkStart')
    bs.set(q('w:id'), str(next_id)); bs.set(q('w:name'), name)
    be = OxmlElement('w:bookmarkEnd'); be.set(q('w:id'), str(next_id))
    next_id += 1
    idx = 1 if p.find(q('w:pPr')) is not None else 0
    p.insert(idx, bs)
    p.append(be)

# ---------- 3. 正文引用改内部超链接 ----------
RPR_SUP = ('<w:rPr>'
           '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="宋体"/>'
           '<w:b w:val="0"/><w:color w:val="000000"/>'
           '<w:sz w:val="24"/><w:szCs w:val="24"/>'
           '<w:u w:val="none"/><w:vertAlign w:val="superscript"/>'
           '</w:rPr>')

cite_pat = re.compile(r'\[(\d{1,2})\]')
skip = {id(p) for p in ref_paras.values()}
links = 0
for p in body.iter(q('w:p')):
    if id(p) in skip:
        continue
    if any(a.tag == q('w:tbl') for a in p.iterancestors()):
        continue
    if not any(q('w:r') is not None for _ in [0]):
        pass
    for r in list(p.findall(q('w:r'))):
        t = r.find(q('w:t'))
        if t is None:
            continue
        s = t.text or ''
        if not re.fullmatch(r'(\[\d{1,2}\])+', s):
            continue
        nums = [int(x) for x in cite_pat.findall(s)]
        if any(n not in bm_name for n in nums):
            continue
        for n in nums:
            xml = ('<w:hyperlink %s w:anchor="%s" w:history="1">'
                   '<w:r>%s<w:t>[%d]</w:t></w:r></w:hyperlink>') % (nsdecls('w'), bm_name[n], RPR_SUP, n)
            r.addprevious(parse_xml(xml))
            links += 1
        p.remove(r)
print("hyperlinks:", links)

# ---------- 4. 封面去表格 ----------
def rp(size=28, bold=True):
    return ('<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="宋体"/>'
            '<w:b w:val="%s"/><w:color w:val="000000"/>'
            '<w:sz w:val="%d"/><w:szCs w:val="%d"/></w:rPr>') % ('1' if bold else '0', size, size)


def run_txt(t, size=28, bold=True):
    return '<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % (rp(size, bold), t)


def run_tab(size=28, bold=True):
    return '<w:r>%s<w:tab/></w:r>' % rp(size, bold)


def cover_para(inner, tabs='', line=540, left=1420):
    tab_xml = ''
    if tabs:
        tab_xml = '<w:tabs>' + ''.join(
            '<w:tab w:val="right" w:leader="underscore" w:pos="%d"/>' % p for p in tabs) + '</w:tabs>'
    return ('<w:p %s><w:pPr>%s<w:spacing w:before="0" w:after="0" w:line="%d" w:lineRule="exact"/>'
            '<w:ind w:left="%d" w:firstLine="0"/><w:jc w:val="left"/></w:pPr>%s</w:p>') % (
        nsdecls('w'), tab_xml, line, left, inner)


U = '\u3000'  # 全角空格
cover_xml = [
    cover_para(run_txt('题' + U * 2 + '目' + U) + run_tab(), tabs=[7400]),
    cover_para(run_txt('学' + U * 2 + '院' + U) + run_tab(), tabs=[7400]),
    cover_para(run_txt('专业班级' + U) + run_tab(), tabs=[7400]),
    cover_para(run_txt('学生姓名' + U) + run_tab() + run_txt('学' + U + '号' + U) + run_tab(),
               tabs=[5000, 7400]),
    cover_para(run_txt('指导教师' + U) + run_tab(), tabs=[7400]),
]

# 找到封面表格（第 1 个 table 且只有 2 列、含“题    目”）
cover_tbl = None
for tbl in doc.tables:
    txt = ''.join(t.text or '' for t in tbl.iter(q('w:t')))
    if '题' in txt and '指导教师' in txt and len(tbl.findall(q('w:tr'))) == 5:
        cover_tbl = tbl._tbl
        break
assert cover_tbl is not None, "cover table not found"

anchor = cover_tbl
for xml in cover_xml:
    el = parse_xml(xml)
    anchor.addnext(el)
    anchor = el
body.remove(cover_tbl)

# 日期留空
for p in body.iter(q('w:p')):
    txt = ''.join(t.text or '' for t in p.iter(q('w:t')))
    if re.match(r'^\s*20\d\d\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日\s*$', txt):
        runs = p.findall(q('w:r'))
        if runs:
            for extra in runs[1:]:
                p.remove(extra)
            r0 = runs[0]
            for t in r0.findall(q('w:t')):
                r0.remove(t)
            t = OxmlElement('w:t')
            t.text = '        ' + U + '年        ' + U + '月        ' + U + '日'
            t.set(qn('xml:space'), 'preserve')
            r0.append(t)
        break

if not os.path.exists(os.path.dirname(BAK)):
    os.makedirs(os.path.dirname(BAK))
shutil.copyfile(SRC, BAK)
doc.save(SRC)
print("saved, backup at", BAK)
