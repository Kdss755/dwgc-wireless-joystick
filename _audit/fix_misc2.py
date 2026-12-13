# -*- coding: utf-8 -*-
"""重画图2.2（终端层文字溢出修正）；修 六个→七个、预算补数据线、图2.3 说明；补页码。"""
import copy
import docx
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

# ---------- 1. 重画图2.2 架构图 ----------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.font_manager import FontProperties

CM = 1 / 2.54
FP10 = FontProperties(fname=r"C:\Windows\Fonts\simsun.ttc", size=10.5)


def box(ax, x, y, w, h, lines, step=0.6, lw=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="square,pad=0",
                                linewidth=lw, edgecolor="black", facecolor="white"))
    n = len(lines)
    total = (n - 1) * step
    for i, ln in enumerate(lines):
        yy = y + h / 2 + total / 2 - i * step
        ax.text(x + w / 2, yy, ln, ha="center", va="center", fontproperties=FP10)


W, H = 13.4, 7.6
fig = plt.figure(figsize=(W * CM, H * CM))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")

lx, lw = 0.2, 2.55
bh = 1.5
rows = [
    (5.90, "云平台\n配置层",
     [["OneNET 物模型", "4 套档案 + 摘要"], ["固件升级通道", "HTTP 分片 / CRC"]]),
    (4.10, "应用层",
     [["上位机 Qt 6", "坐标·曲线·参数"], ["移动端 Qt for Android", "引导·下发·备份"]]),
    (2.30, "无线链路层",
     [["2.4 GHz Wi-Fi / UDP", "100 帧/s，心跳 10 帧/s"], ["断线判定 + 三级退避", "200 / 400 / 800 ms"]]),
]
for y, label, blocks in rows:
    box(ax, lx, y, lw, bh, label.split("\n"), lw=1.1)
    n = len(blocks)
    avail = 13.0 - 3.05
    bw = (avail - 0.35 * (n - 1)) / n
    for i, lines in enumerate(blocks):
        box(ax, 3.05 + i * (bw + 0.35), y, bw, bh, lines)

# 终端层：三块，宽度按文字实际长度分配
y = 0.50
box(ax, lx, y, lw, bh, ["终端层", "ESP32-S3"], lw=1.1)
term = [(3.05, 3.30, ["四轴与扳机采样", "ADC1 200 Hz"]),
        (6.70, 2.55, ["六轴体感", "I2C 100 Hz"]),
        (9.60, 3.40, ["交互与输出", "三键·OLED·HID", "NVS 四套配置"])]
for x, w, lines in term:
    box(ax, x, y, w, bh, lines)

ax.text(W / 2, 0.22, "", ha="center", va="center", fontproperties=FP10)
fig.savefig(r"D:\DWGC\_audit\fig_arch3.png", dpi=300, facecolor="white")
plt.close(fig)
print("图2.2 已重画")

# ---------- 2. 文字与页码 ----------
F = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d = docx.Document(F)

items = []
def walk(c):
    for ch in c.iterchildren():
        t = ch.tag.split('}')[-1]
        if t == 'p':
            items.append(Paragraph(ch, d))
        elif t == 'tbl':
            for r in Table(ch, d).rows:
                for cc in r.cells:
                    walk(cc._tc)
walk(d.element.body)

def sub(p, old, new):
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            return True
    return False

# 2.1 六个→七个
p = next(x for x in items if '归纳起来有六个关键问题' in x.text)
assert sub(p, '六个关键问题', '七个关键问题')
print("1/4 关键问题数量已改")

# 2.2 预算补数据线 6 元（照原格式插入独立数字 run）
p = next(x for x in items if x.text.startswith('预算是本次可行性判断'))
r16, r17, r18 = p.runs[16], p.runs[17], p.runs[18]
assert r16.text == '元、杜邦线' and r17.text == '4' and r18.text == '元、电阻', (r16.text, r17.text, r18.text)
n1 = copy.deepcopy(r16._element)
n2 = copy.deepcopy(r17._element)
for el, txt in ((n1, '元、数据线'), (n2, '6')):
    for t in el.findall(qn('w:t')):
        el.remove(t)
    te = el.makeelement(qn('w:t'), {})
    te.text = txt
    el.append(te)
r18._element.addprevious(n1)
r18._element.addprevious(n2)
print("2/4 预算已补数据线，新合计 112 元")

# 2.3 图2.3 口径说明
p = next(x for x in items if x.text.strip() == '终端内部的数据处理流程如图2.3所示。')
assert sub(p, '终端内部的数据处理流程如图2.3所示。',
           '终端内部的数据处理流程如图2.3所示；图中为摇杆主链，体感通道在采样后即分流，'
           '经互补滤波后单独成帧，不进入滤波与死区环节。')
print("3/4 图2.3 说明已补")

# 2.4 页码
for idx, s in enumerate(d.sections):
    if idx == 0:
        continue
    s.footer.is_linked_to_previous = False
    p = s.footer.paragraphs[0] if s.footer.paragraphs else s.footer.add_paragraph()
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = Pt(12)
    run = p.add_run()
    run.font.size = Pt(9)
    run.font.name = '宋体'
    rPr = run._element.get_or_add_rPr()
    rf = rPr.find(qn('w:rFonts'))
    if rf is None:
        rf = rPr.makeelement(qn('w:rFonts'), {})
        rPr.insert(0, rf)
    rf.set(qn('w:eastAsia'), '宋体')
    rf.set(qn('w:ascii'), '宋体')
    rf.set(qn('w:hAnsi'), '宋体')
    for tag, attr, text in ((('w:fldChar'), ('w:fldCharType'), 'begin'),
                            (('w:instrText'), None, ' PAGE  \\* MERGEFORMAT '),
                            (('w:fldChar'), ('w:fldCharType'), 'separate'),
                            (('w:t'), None, '1'),
                            (('w:fldChar'), ('w:fldCharType'), 'end')):
        e = run._element.makeelement(qn(tag), {qn(attr): text} if attr else {})
        if attr is None:
            e.text = text
        run._element.append(e)
print("4/4 页码已加到第 2-4 节页脚")

# 2.5 替换 image2（架构图）
import zipfile, shutil, os
new_img = r"D:\DWGC\_audit\fig_arch3.png"
tmp = F + ".tmp"
old = zipfile.ZipFile(F)
new = zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED)
for it in old.infolist():
    data = old.read(it.filename)
    if it.filename == 'word/media/image2.png':
        data = open(new_img, 'rb').read()
    new.writestr(it, data)
new.close()
old.close()
os.replace(tmp, F)
print("图2.2 已替换进 docx")
