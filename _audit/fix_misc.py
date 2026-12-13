# -*- coding: utf-8 -*-
"""修 4 处：六个→七个关键问题；预算补数据线；图2.3 加口径说明；补页码。"""
import copy
import docx
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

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

# 1) 六个关键问题 → 七个
p = next(x for x in items if '归纳起来有六个关键问题' in x.text)
assert sub(p, '六个关键问题', '七个关键问题')
print('1/4 关键问题数量已改')

# 2) 预算补数据线，合计对得上
p = next(x for x in items if x.text.startswith('预算是本次可行性判断'))
assert sub(p, '面包板6元、杜邦线4元、', '面包板6元、杜邦线4元、数据线6元、')
print('2/4 预算已补数据线')

# 3) 图2.3 口径说明
p = next(x for x in items if x.text.strip() == '终端内部的数据处理流程如图2.3所示。')
assert sub(p, '终端内部的数据处理流程如图2.3所示。',
           '终端内部的数据处理流程如图2.3所示；图中为主链，体感通道在采样后即分流，'
           '经互补滤波后单独成帧，不进入滤波与死区环节。')
print('3/4 图2.3 说明已补')

# 4) 页码：2-4 节页脚居中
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
    fld1 = run._element.makeelement(qn('w:fldChar'), {qn('w:fldCharType'): 'begin'})
    instr = run._element.makeelement(qn('w:instrText'), {})
    instr.text = ' PAGE  \\* MERGEFORMAT '
    fld2 = run._element.makeelement(qn('w:fldChar'), {qn('w:fldCharType'): 'separate'})
    txt = run._element.makeelement(qn('w:t'), {})
    txt.text = '1'
    fld3 = run._element.makeelement(qn('w:fldChar'), {qn('w:fldCharType'): 'end'})
    for e in (fld1, instr, fld2, txt, fld3):
        run._element.append(e)
print('4/4 页码已加到第2-4节页脚')

d.save(F)
print('saved')
