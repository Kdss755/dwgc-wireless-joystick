import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph

SRC = r"D:\DWGC\_audit\r_new15.docx"
OUT = r"D:\DWGC\_audit\r_new17.docx"

OLD = ("采样周期与功耗分别用逻辑分析仪与 USB 电压电流表测量，校准重复性由连续三次校准结果比对给出；"
       "每轮测试开始前先记录一次环境温度、供电电压与占用信道，作为本轮工况标记写入原始记录。")
NEW = ("每轮测试开始前先记录一次环境温度、供电电压与占用信道，作为本轮工况标记写入原始记录；"
       "单次结果超出判定阈值时，先核对本轮工况记录与仪器量程设置，再决定是否复测，"
       "避免把环境波动误记为指标未达成。")

d = docx.Document(SRC)

ok = False
for tb in d.element.body.iter(qn("w:tbl")):
    for p in tb.iter(qn("w:p")):
        P = Paragraph(p, None)
        if OLD in P.text:
            for r in P.runs:
                if OLD in r.text:
                    r.text = r.text.replace(OLD, NEW)
                    ok = True
                    break
print("text", ok)

# 续表题行加高到 45 磅，使其无法单独停在上一页页脚
for tb in d.element.body.iter(qn("w:tbl")):
    txt = "".join(x.text or "" for x in tb.iter(qn("w:t")))
    if "（续）" not in txt:
        continue
    rows = tb.findall(qn("w:tr"))
    for tr in rows[:1]:
        cells = tr.findall(qn("w:tc"))
        ft = "".join(x.text or "" for x in cells[0].iter(qn("w:t")))
        if "表2.3" not in ft:
            continue
        trPr = tr.find(qn("w:trPr"))
        if trPr is None:
            trPr = OxmlElement("w:trPr")
            tr.insert(0, trPr)
        h = trPr.find(qn("w:trHeight"))
        if h is None:
            h = OxmlElement("w:trHeight")
            trPr.append(h)
        h.set(qn("w:val"), "900")
        h.set(qn("w:hRule"), "atLeast")
        print("title row height 900")

d.save(OUT)
print("saved")
