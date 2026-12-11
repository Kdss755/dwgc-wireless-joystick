import docx
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph

SRC = r"D:\DWGC\_audit\r_new6.docx"
OUT = r"D:\DWGC\_audit\r_new8.docx"

d = docx.Document(SRC)

ADD = ("每轮记录不少于 1000 帧有效样本，剔除上电预热的前 100 帧与断链重连后的首帧再计入统计；"
       "判定区间取 3 轮中位值的上下界，报告中同时给出实测最差值。")

for tb in d.element.body.iter(qn("w:tbl")):
    for tr in tb.findall(qn("w:tr")):
        for tc in tr.findall(qn("w:tc")):
            for p in tc.findall(qn("w:p")):
                P = Paragraph(p, None)
                t = P.text.strip()
                if "主要指标与验证方法（续）" in t and len(t) < 40:
                    P.paragraph_format.space_before = Pt(24)
                    print("spacing set on 续表题")
                if t.startswith("（3）判定与归档口径") and ADD not in t:
                    if P.runs:
                        P.runs[-1].text = P.runs[-1].text + ADD
                    print("append judge text")

d.save(OUT)
print("saved")
