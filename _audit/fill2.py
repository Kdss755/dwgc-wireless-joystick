import docx
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.shared import Pt

SRC = r"D:\DWGC\_audit\r_new10.docx"
OUT = r"D:\DWGC\_audit\r_new15.docx"

d = docx.Document(SRC)

# 续表题段前回到 6 磅（不靠 spacing 撑）
for tb in d.element.body.iter(qn("w:tbl")):
    for p in tb.iter(qn("w:p")):
        P = Paragraph(p, None)
        if P.text.strip().startswith("表2.3") and "（续）" in P.text:
            P.paragraph_format.space_before = Pt(6)

ADD1 = ("采样周期与功耗分别用逻辑分析仪与 USB 电压电流表测量，校准重复性由连续三次校准结果比对给出；"
        "每轮测试开始前先记录一次环境温度、供电电压与占用信道，作为本轮工况标记写入原始记录。")
ADD2 = ("异常帧的处理顺序为先查采样侧（定时器抖动、ADC 通道配置），再查链路侧（序号缺口、重传与退避），"
        "最后查上位机解析，三级逐层排除后才记为指标未达成。")

for tb in d.element.body.iter(qn("w:tbl")):
    for p in tb.iter(qn("w:p")):
        P = Paragraph(p, None)
        t = P.text.strip()
        if t.startswith("测试在5 m同房间") and ADD1 not in t:
            if P.runs:
                P.runs[-1].text = P.runs[-1].text + ADD1
                print("add1 ok")
        elif t.startswith("（3）判定与归档口径") and ADD2 not in t:
            if P.runs:
                P.runs[-1].text = P.runs[-1].text + ADD2
                print("add2 ok")

d.save(OUT)
print("saved")
