import copy, re
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
FUNC = r"D:\DWGC\_audit\fig_func.png"
ARCH = r"D:\DWGC\_audit\fig_arch.png"
FLOW = r"D:\DWGC\_audit\fig_flow.png"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"

d = Document(SRC)
body = d.element.body


def txt(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


def set_para_text(p, s):
    ts = list(p.iter(qn("w:t")))
    if not ts:
        raise RuntimeError("no w:t")
    ts[0].text = s
    for t in ts[1:]:
        t.text = ""


def replace_in_run(p, old, new):
    for r in p.findall(qn("w:r")):
        ts = r.findall(qn("w:t"))
        cur = "".join(t.text or "" for t in ts)
        if old in cur:
            ts[0].text = cur.replace(old, new)
            for t in ts[1:]:
                t.text = ""
            return True
    return False


def set_image(p, rid, cx, cy):
    dr = p.find(".//" + qn("w:drawing"))
    blip = dr.find(".//" + "{%s}blip" % A)
    blip.set("{%s}embed" % R, rid)
    ext = dr.find(".//" + "{%s}extent" % WP)
    ext.set("cx", str(cx))
    ext.set("cy", str(cy))
    ae = dr.find(".//" + "{%s}ext" % A)
    ae.set("cx", str(cx))
    ae.set("cy", str(cy))


paras = list(body.iter(qn("w:p")))
P78, P79, P80 = paras[78], paras[79], paras[80]
P112, P113, P114 = paras[112], paras[113], paras[114]

old_rid = P79.find(".//" + "{%s}blip" % A).get("{%s}embed" % R)
rid_func, _ = d.part.get_or_add_image(FUNC)
rid_arch, _ = d.part.get_or_add_image(ARCH)
rid_flow, _ = d.part.get_or_add_image(FLOW)

# ---- 2.1：图2.1 换成功能模块图
assert replace_in_run(P78, "系统总体结构如图2.1所示。", "本课题的功能模块划分如图2.1所示。")
set_image(P79, rid_func, 4824000, 3600000)
set_para_text(P80, "图2.1  功能模块")

# ---- 2.3.1：原系统结构图下移为图2.2，流程图改为图2.3
assert replace_in_run(P112, "终端内部的数据处理流程如图2.2所示。", "系统总体结构如图2.2所示。")

img_sys = copy.deepcopy(P79)
set_image(img_sys, rid_arch, 4824000, 2736000)

cap_sys = copy.deepcopy(P80)
set_para_text(cap_sys, "图2.2  系统总体结构")

txt_23 = copy.deepcopy(P112)
set_para_text(txt_23, "终端内部的数据处理流程如图2.3所示。")

P113.addprevious(img_sys)
P113.addprevious(cap_sys)
P113.addprevious(txt_23)

set_image(P113, rid_flow, 4824000, 3168000)
set_para_text(P114, "图2.3  终端数据处理流程")

# ---- 引用：[n] 包成超链接，锚点 refN
pat = re.compile(r"\[(\d+)\]")
n_link = 0
for p in body.iter(qn("w:p")):
    for r in list(p.findall(qn("w:r"))):
        rpr = r.find(qn("w:rPr"))
        va = rpr.find(qn("w:vertAlign")) if rpr is not None else None
        if va is None or va.get(qn("w:val")) != "superscript":
            continue
        s = "".join(t.text or "" for t in r.findall(qn("w:t")))
        parts = pat.split(s)
        if len(parts) < 3:
            continue
        # parts = [pre, num, mid, num, ..., tail]
        elems = []
        pre = parts[0]
        if pre:
            rr = copy.deepcopy(r)
            for t in rr.findall(qn("w:t")):
                t.text = None
            rr.findall(qn("w:t"))[0].text = pre
            elems.append(rr)
        for j in range(1, len(parts), 2):
            num = parts[j]
            mid = parts[j + 1] if j + 1 < len(parts) else ""
            bodyrun = copy.deepcopy(r)
            for t in bodyrun.findall(qn("w:t")):
                t.text = None
            bodyrun.findall(qn("w:t"))[0].text = "[" + num + "]"
            hl = OxmlElement("w:hyperlink")
            hl.set(qn("w:anchor"), "ref" + num)
            hl.set(qn("w:history"), "1")
            hl.append(bodyrun)
            elems.append(hl)
            n_link += 1
            if mid:
                rr = copy.deepcopy(r)
                for t in rr.findall(qn("w:t")):
                    t.text = None
                rr.findall(qn("w:t"))[0].text = mid
                elems.append(rr)
        for e in elems:
            r.addprevious(e)
        r.getparent().remove(r)

print("links:", n_link)
d.save(SRC)
print("saved")

