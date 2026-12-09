import copy, re, shutil, os
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from lxml import etree

SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版.docx"
OUT = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版.docx"

doc = Document(SRC)
body = doc.element.body
ps = list(body.iter(qn("w:p")))


def ptext(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


# 1) 找参考文献标题与条目
head = None
for i, p in enumerate(ps):
    if ptext(p).strip().endswith("参考文献"):
        head = i
        break
refs = []
for p in ps[head + 1:]:
    t = ptext(p).strip()
    if not t:
        continue
    if t.startswith("项目可行性报告") or t.startswith("指导教师意见"):
        break
    refs.append(p)
print("refs", len(refs))

# 书签 id 起点
ids = [int(b.get(qn("w:id"))) for b in body.iter(qn("w:bookmarkStart"))]
nid = (max(ids) + 1) if ids else 1

CITE = re.compile(r"\[(\d+)\]")


def new_el(tag, **attrs):
    el = OxmlElement(tag)
    for k, v in attrs.items():
        el.set(qn(k), v)
    return el


# 2) 给条目加序号 + 书签
for idx, p in enumerate(refs, 1):
    runs = [r for r in p.findall(qn("w:r"))]
    if not runs:
        continue
    # 取首个有文本的 run 的 rPr 作为格式
    tpl = runs[0]
    nr = copy.deepcopy(tpl)
    for t in nr.findall(qn("w:t")):
        nr.remove(t)
    for br in nr.findall(qn("w:br")):
        nr.remove(br)
    t = OxmlElement("w:t")
    t.text = "[%d] " % idx
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    nr.append(t)
    pPr = p.find(qn("w:pPr"))
    first = runs[0]
    first.addprevious(nr)
    bs = new_el("w:bookmarkStart", **{"w:id": str(nid), "w:name": "ref%d" % idx})
    nr.addprevious(bs)
    be = new_el("w:bookmarkEnd", **{"w:id": str(nid)})
    last = [r for r in p.findall(qn("w:r"))][-1]
    # 书签结束放在段落最后
    if pPr is not None:
        p.append(be)
    else:
        p.append(be)
    nid += 1

# 3) 正文引用转内部超链接
targets = [p for p in ps[:head]]


def split_run_like(run, pieces):
    """pieces: list of (kind, text) kind in text/link/n"""
    out = []
    for kind, txt in pieces:
        r = copy.deepcopy(run)
        for t in r.findall(qn("w:t")):
            r.remove(t)
        for br in r.findall(qn("w:br")):
            r.remove(br)
        for draw in r.findall(qn("w:drawing")):
            r.remove(draw)
        for pic in r.findall(qn("w:pict")):
            r.remove(pic)
        t = OxmlElement("w:t")
        t.text = txt
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        r.append(t)
        out.append((kind, r))
    return out


converted = 0
for p in targets:
    for r in list(p.findall(qn("w:r"))):
        ts = r.findall(qn("w:t"))
        if len(ts) != 1:
            continue
        txt = ts[0].text or ""
        if not CITE.search(txt):
            continue
        pieces, pos = [], 0
        for m in CITE.finditer(txt):
            if m.start() > pos:
                pieces.append(("text", txt[pos:m.start()]))
            pieces.append(("link", m.group(0), m.group(1)))
            pos = m.end()
        if pos < len(txt):
            pieces.append(("text", txt[pos:]))
        parent = r.getparent()
        seq = []
        for pc in pieces:
            if len(pc) == 2:
                kind, t2 = pc
                num = None
            else:
                kind, t2, num = pc
            if kind == "text":
                seq.append(split_run_like(r, [("text", t2)])[0][1])
            else:
                seq.append(("link", split_run_like(r, [("text", t2)])[0][1], num))
        for item in seq:
            if isinstance(item, tuple):
                _, rr, num = item
                hl = new_el("w:hyperlink", **{"w:anchor": "ref%s" % num, "w:history": "1"})
                hl.append(rr)
                parent.insert(list(parent).index(r), hl)
                converted += 1
            else:
                parent.insert(list(parent).index(r), item)
        parent.remove(r)

print("links", converted)

try:
    doc.save(OUT)
    print("saved same", OUT)
except PermissionError:
    OUT2 = OUT.replace(".docx", "-交叉引用.docx")
    doc.save(OUT2)
    print("saved alt", OUT2)
