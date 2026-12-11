import docx
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.shared import Pt

SRC = r"D:\DWGC\_audit\r_new6.docx"
OUT = r"D:\DWGC\_audit\r_new9.docx"

d = docx.Document(SRC)

# 1) 定位外层框表格中包含“（续）”内表的单元格
inner = None
for tb in d.element.body.iter(qn("w:tbl")):
    txt = "".join(x.text or "" for x in tb.iter(qn("w:t")))
    if "主要指标与验证方法（续）" in txt and len(tb.findall(qn("w:tr"))) >= 4 and len(tb.findall(qn("w:tr"))) <= 8:
        if "3(1)" not in txt:
            inner = tb
print("inner", inner is not None)
tc = inner.getparent()
print("parent tag", tc.tag.split("}")[1])

# 2) 把正文里“注：…”与“（3）判定…”两段搬进该单元格
body_pars = [el for el in d.element.body if el.tag == qn("w:p")]
moved = []
for p in body_pars:
    t = "".join(x.text or "" for x in p.iter(qn("w:t"))).strip()
    if t.startswith("注：") or t.startswith("（3）判定与归档口径"):
        moved.append(p)
print("moved", len(moved))
for p in moved:
    d.element.body.remove(p)
# 依次插到内表之后
anchor = inner
ADD = ("每轮记录不少于 1000 帧有效样本，剔除上电预热的前 100 帧与断链重连后的首帧再计入统计；"
       "判定区间取 3 轮中位值的上下界，报告中同时给出实测最差值。")
for p in moved:
    t = "".join(x.text or "" for x in p.iter(qn("w:t"))).strip()
    if t.startswith("（3）判定与归档口径"):
        P = Paragraph(p, None)
        first_run = p.find(qn("w:r"))
        if first_run is not None:
            ts = first_run.findall(qn("w:t"))
            if ts:
                ts[-1].text = (ts[-1].text or "") + ADD
                ts[-1].set(qn("xml:space"), "preserve")
    anchor.addnext(p)
    anchor = p

# 3) 续表题段前 24 磅，避免裸题落在上一页页脚
for tb in d.element.body.iter(qn("w:tbl")):
    for p in tb.iter(qn("w:p")):
        P = Paragraph(p, None)
        if P.text.strip().startswith("表2.3") and "（续）" in P.text:
            P.paragraph_format.space_before = Pt(24)

d.save(OUT)
print("saved")
