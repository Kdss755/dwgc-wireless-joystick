import docx, copy, re
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph

SRC = r"D:\DWGC\_audit\r_new.docx"
OUT = r"D:\DWGC\_audit\r_new2.docx"

d = docx.Document(SRC)

# ---------- A. 参考文献压缩为固定行距 ----------
n_ref = 0
for tb in d.element.body.iter(qn("w:tbl")):
    for tr in tb.findall(qn("w:tr")):
        for tc in tr.findall(qn("w:tc")):
            for p in tc.findall(qn("w:p")):
                P = Paragraph(p, None)
                if re.match(r"^\[\d+\]", P.text.strip()):
                    pf = P.paragraph_format
                    pf.line_spacing = docx.shared.Pt(15.4)
                    pf.space_before = docx.shared.Pt(0)
                    pf.space_after = docx.shared.Pt(0)
                    n_ref += 1
print("refs", n_ref)


# ---------- B. 表2.3 续表后加表注与判定口径 ----------
def make_par(text, size=9, before=3, after=0, bold_prefix=None):
    p = OxmlElement("w:p")
    pPr = OxmlElement("w:pPr")
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), str(int(before * 20)))
    sp.set(qn("w:after"), str(int(after * 20)))
    sp.set(qn("w:line"), "240")
    sp.set(qn("w:lineRule"), "auto")
    pPr.append(sp)
    ind = OxmlElement("w:ind")
    ind.set(qn("w:firstLine"), "0")
    ind.set(qn("w:firstLineChars"), "0")
    pPr.append(ind)
    p.append(pPr)
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    f = OxmlElement("w:rFonts")
    f.set(qn("w:ascii"), "Times New Roman")
    f.set(qn("w:hAnsi"), "Times New Roman")
    f.set(qn("w:eastAsia"), "宋体")
    f.set(qn("w:hint"), "eastAsia")
    rPr.append(f)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(size * 2))
    rPr.append(sz)
    szcs = OxmlElement("w:szCs")
    szcs.set(qn("w:val"), str(size * 2))
    rPr.append(szcs)
    r.append(rPr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    r.append(t)
    p.append(r)
    return p


NOTE = ("注：“任务书底线”列摘自任务书第四部分第3条的最低要求，表中目标值为本课题的争取值；"
        "两列并列考核，同一指标取较严者判定。")
JUDGE = ("（3）判定与归档口径。每项指标连续测 3 轮，取 3 轮的中位值作为判定依据，单轮超出底线一次即复测一轮，"
         "复测仍超出则记为未达成，并回到固件或电路上定位原因。实测数据按“日期—工况—指标编号”命名归档，"
         "与《项目数据记录与理论对照》一一对应，报告中出现的每个数值都能追到当次记录；"
         "环境温度、供电电压与信道在每轮测试开始时记录一次，用于排除工况漂移带来的误判。")

target_tc = None
for tb in d.element.body.iter(qn("w:tbl")):
    for p in tb.iter(qn("w:p")):
        if "主要指标与验证方法（续）" in "".join(x.text or "" for x in p.iter(qn("w:t"))):
            target_tc = tb.getparent()
            break
    if target_tc is not None:
        break

print("found cell", target_tc is not None)
if target_tc is not None:
    for inner in target_tc.findall(qn("w:tbl")):
        txt = "".join(x.text or "" for x in inner.iter(qn("w:t")))
        if "主要指标与验证方法（续）" in txt:
            note = make_par(NOTE)
            judge = make_par(JUDGE, before=6)
            inner.addnext(note)
            note.addnext(judge)
            print("inserted after 续表")
            break

d.save(OUT)
print("saved")
