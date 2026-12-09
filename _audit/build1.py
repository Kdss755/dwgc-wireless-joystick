import copy, io, pathlib, shutil, re
from lxml import etree
from docx import Document
from docx.oxml.ns import qn, nsdecls
from docx.oxml import OxmlElement, parse_xml
from docx.shared import Pt

TPL = r"D:\DWGC\_audit\模板A.docx"
SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
OUT = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx"

shutil.copyfile(TPL, OUT)
d = Document(OUT)
src = Document(SRC)
body = d.element.body
children = list(body)

# ---------- 1. 封面填写 ----------
def units(s):
    return sum(2 if ord(c) > 127 else 1 for c in s)

def rebuild_field(p, new_values):
    """把段落中的下划线空白段依次替换为 new_values，保持整段字符宽度。"""
    runs = p.findall(qn("w:r"))
    segs = []
    cur = []
    for r in runs:
        rpr = r.find(qn("w:rPr"))
        is_u = rpr is not None and rpr.find(qn("w:u")) is not None
        txt = "".join(x.text or "" for x in r.iter(qn("w:t")))
        if is_u:
            cur.append((r, txt))
        else:
            if cur:
                segs.append(cur)
                cur = []
    if cur:
        segs.append(cur)
    if len(segs) < len(new_values):
        raise RuntimeError(f"下划线段数不足: {len(segs)} < {len(new_values)}")
    total_units = units("".join(t for _, t in segs[len(new_values) - 1]))
    for si, val in enumerate(new_values):
        seg = segs[si]
        old = "".join(t for _, t in seg)
        budget = units(old)
        v_u = units(val)
        pad = max(2, budget - v_u)
        left = 2
        right = pad - left
        text = " " * left + val + " " * right
        # 按字符宽度分配：中文占2，空格占1
        idx = 0
        for r, t in seg:
            if idx <= 0:
                r_t = ""
            n = units(t)
            take = min(n, len(text) - idx) if False else None
            idx += 0
        # 简化：整段文字写入第一个 run，其余清空
        first = seg[0][0]
        ts = first.findall(qn("w:t"))
        if not ts:
            t = OxmlElement("w:t")
            first.append(t)
            ts = [t]
        ts[0].text = text
        ts[0].set(qn("xml:space"), "preserve")
        for t in ts[1:]:
            t.text = ""
        for r, _ in seg[1:]:
            for t in r.findall(qn("w:t")):
                t.text = ""

rebuild_field(children[7], ["无线体感游戏摇杆系统设计与实现"])
rebuild_field(children[9], ["物联网工程（3+2）2023-01"])
rebuild_field(children[10], ["李阳", "2025520957"])
rebuild_field(children[11], ["刘 昶/ 王阳"])

# 日期
tr = children[17].findall(qn("w:r"))
ts = [t for r in tr for t in r.findall(qn("w:t"))]
if ts:
    ts[0].text = "2026 年 12 月 7 日"
    for t in ts[1:]:
        t.text = ""

# ---------- 2. 删除模板中的空白段与旧标题 ----------
for idx in list(range(19, 44)) + [44, 46, 47, 48, 49, 50, 51, 53, 55, 57, 60, 62, 64]:
    body.remove(children[idx])

# ---------- 3. 准备四个两行外框表 ----------
tbl1_shell = children[45]     # 模板 §1 外框（2 行）
tbl2 = children[52]           # 模板 §2 外框
tbl_old3h = children[56]      # §3 标题表
tbl_old3 = children[58]
tbl_opin_h = children[61]
tbl_opin = children[63]
sect54 = children[54]
sect59 = children[59]
sectbody = children[65]

# 新建 sectPr 段落（复制 sect54）
def make_sect_para(template_sect):
    p = parse_xml(f'<w:p {nsdecls("w")}><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/></w:pPr></w:p>')
    ppr = p.find(qn("w:pPr"))
    ppr.append(copy.deepcopy(template_sect))
    return p

# 去掉旧的 §3 / 意见表，改为统一的两行框
body.remove(tbl_old3h)
body.remove(tbl_old3)
body.remove(tbl_opin_h)
body.remove(tbl_opin)

def new_frame(shell, heading):
    t = copy.deepcopy(shell)
    rows = t.findall(qn("w:tr"))
    for r in rows[1:]:
        t.remove(r)
    return t

print("cover ok, children now", len(body))
d.save(OUT)
print("saved stage1")
