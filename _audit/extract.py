import json, re
from docx import Document
from docx.oxml.ns import qn
from lxml import etree

SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版-三线表.docx"
d = Document(SRC)
body = d.element.body
frames = [c for c in body if c.tag == qn("w:tbl")]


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
        res.append([txt, sup])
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
        return "h2"
    if "24" in sizes and "黑体" in fonts and bold:
        return "h3"
    if sizes == {"21"}:
        return "cap"
    return "p"


def table_matrix(tbl):
    rows = []
    for tr in tbl.findall(qn("w:tr")):
        cells = []
        for tc in tr.findall(qn("w:tc")):
            span = 1
            pr = tc.find(qn("w:tcPr"))
            gs = pr.find(qn("w:gridSpan")) if pr is not None else None
            if gs is not None:
                span = int(gs.get(qn("w:val")))
            paras = []
            for p in tc.findall(qn("w:p")):
                txt = "".join(t.text or "" for t in p.iter(qn("w:t"))).strip()
                if txt:
                    paras.append(txt)
            cells.append({"span": span, "text": "\n".join(paras)})
        rows.append(cells)
    return rows


def extract(frame):
    tc = frame.findall(qn("w:tr"))[-1].findall(qn("w:tc"))[0]
    items = []
    for ch in tc:
        ln = etree.QName(ch).localname
        if ln == "p":
            dr = ch.find(".//" + qn("w:drawing"))
            if dr is not None:
                ext = dr.find(".//" + qn("wp:extent"))
                blip = [e for e in dr.iter() if etree.QName(e).localname == "blip"][0]
                items.append({"t": "img", "rid": blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"),
                              "cx": int(ext.get("cx")), "cy": int(ext.get("cy"))})
                continue
            rs = runs_of(ch)
            if rs:
                items.append({"t": classify(ch), "runs": rs})
        elif ln == "tbl":
            items.append({"t": "tbl", "rows": table_matrix(ch)})
    return items


out = {}
for i in range(4):
    out[f"frame{i}"] = extract(frames[i])
json.dump(out, open(r"D:\DWGC\_audit\content.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in out.items():
    print(k, len(v), [it["t"] for it in v][:30])
