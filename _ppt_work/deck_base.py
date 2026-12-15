# -*- coding: utf-8 -*-
"""像素风可行性报告 PPT 生成器（重庆科技大学 · 无线体感游戏摇杆系统）"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree

GEN = r'd:\DWGC\_ppt_work\gen'
ASSETS = r'd:\DWGC\开题报告PPT\assets'

# ---------------- palette ----------------
INK      = RGBColor(0x14, 0x10, 0x1A)
INK2     = RGBColor(0x2A, 0x23, 0x33)
MUTED    = RGBColor(0x6E, 0x65, 0x79)
LINE     = RGBColor(0xDE, 0xD0, 0xC4)
LINE2    = RGBColor(0xC9, 0xB8, 0xA9)
PAPER    = RGBColor(0xFD, 0xF8, 0xF2)
WHITE    = RGBColor(0xFF, 0xFF, 0xFF)
SCHOOL   = RGBColor(0x94, 0x19, 0x6A)
SCHOOL_D = RGBColor(0x64, 0x10, 0x4A)
SCHOOL_T = RGBColor(0xF7, 0xE8, 0xF1)
TEAL     = RGBColor(0x0E, 0x6E, 0x64)
AMBER    = RGBColor(0xC8, 0x78, 0x1E)
GHOST    = RGBColor(0xB9, 0xAE, 0xBB)
GHOST2   = RGBColor(0x8E, 0x84, 0x94)

CN = '思源黑体'
MONO = 'Consolas'

SW, SH = 13.333, 7.5
PX = 1 / 96.0                     # px -> inch


def px(v):
    return Inches(v * PX)


# ---------------- low level helpers ----------------
def set_run(run, size=12, color=INK, bold=False, font=CN, spc=None, italic=False):
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.underline = False
    f.color.rgb = color
    f.name = font
    rPr = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set('typeface', font)
    if spc is not None:
        rPr.set('spc', str(int(spc * 100)))


def textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP, wrap=True):
    tb = slide.shapes.add_textbox(px(x), px(y), px(w), px(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    tf.paragraphs[0].text = ''
    return tb


def para(tf, first=False):
    if first:
        return tf.paragraphs[0]
    return tf.add_paragraph()


def write(slide, x, y, w, h, lines, size=12, color=INK, bold=False, font=CN,
          lh=1.4, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spc=None):
    """lines: str 或 [str | (str, dict)]"""
    if isinstance(lines, str):
        lines = [lines]
    tb = textbox(slide, x, y, w, h, anchor=anchor)
    tf = tb.text_frame
    for i, item in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = lh
        if isinstance(item, tuple):
            txt, ov = item
        else:
            txt, ov = item, {}
        fnt = ov.get('font', font)
        if fnt == MONO and any('\u4e00' <= ch <= '\u9fff' for ch in txt):
            fnt = CN
        r = p.add_run()
        r.text = txt
        set_run(r, ov.get('size', size), ov.get('color', color),
                ov.get('bold', bold), fnt, ov.get('spc', spc))
    return tb


def rect(slide, x, y, w, h, fill=None, line=None, lw=1.0, dash=None, shadow=False):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, px(x), px(y), px(w), px(h))
    shp.shadow.inherit = False
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(lw)
        if dash:
            shp.line.dash_style = dash
    shp.text_frame.word_wrap = True
    shp.text_frame.margin_left = 0
    shp.text_frame.margin_right = 0
    shp.text_frame.margin_top = 0
    shp.text_frame.margin_bottom = 0
    return shp


def pixel_steps(slide, x, y, n=3, unit=6, color=SCHOOL, dx=1, dy=1):
    """阶梯像素装饰：从左上角向右下排布的小方块"""
    for i in range(n):
        rect(slide, x + i * unit * dx, y + i * unit * dy, unit, unit, fill=color)


def card(slide, x, y, w, h, fill=WHITE, line=INK, lw=1.25, bg=PAPER):
    """硬边卡片（直角、无圆角、无阴影）"""
    return rect(slide, x, y, w, h, fill=fill, line=line, lw=lw)


def pixel_dots(slide, x, y, w=10, color=SCHOOL, n=3, unit=2, gap=2):
    for i in range(n):
        rect(slide, x + i * (unit + gap), y, unit, unit, fill=color)


def dither_bar(slide, x, y, w, h=8, cell=8, color=SCHOOL, invert=False):
    """底纹条：方块按错位排列形成抖动感"""
    n = int(w // cell)
    for i in range(n):
        if invert:
            if i % 2 == 0:
                continue
        rect(slide, x + i * cell, y, cell, h, fill=color)


def arrow_down(slide, cx, y, h=26, color=SCHOOL, w=8):
    rect(slide, cx - w / 2, y, w, h - 8, fill=color)
    rect(slide, cx - w, y + h - 8, w * 2, 4, fill=color)
    rect(slide, cx - w + 2, y + h - 4, w * 2 - 4, 4, fill=color)


def arrow_right(slide, x, cy, w=26, color=SCHOOL, t=8):
    rect(slide, x, cy - t / 2, w - 8, t, fill=color)
    rect(slide, x + w - 8, cy - t, 4, t * 2, fill=color)
    rect(slide, x + w - 4, cy - t + 2, 4, t * 2 - 4, fill=color)


def rule(slide, x, y, w, color=INK, lw=1.25):
    ln = slide.shapes.add_connector(1, px(x), px(y), px(x + w), px(y))
    ln.line.color.rgb = color
    ln.line.width = Pt(lw)


def pic(slide, name, x, y, w=None, h=None):
    path = os.path.join(GEN, name)
    kw = {}
    if w:
        kw['width'] = px(w)
    if h:
        kw['height'] = px(h)
    return slide.shapes.add_picture(path, px(x), px(y), **kw)


# ---------------- page chrome ----------------
def page_bg(slide, kind='content'):
    slide.shapes.add_picture(os.path.join(GEN, 'bg_%s.png' % kind),
                             0, 0, width=Inches(SW), height=Inches(SH))


def header(slide, eyebrow, title, no):
    write(slide, 64, 40, 900, 18, eyebrow, size=10, color=SCHOOL, bold=True,
          font=MONO, spc=1.6)
    write(slide, 64, 62, 1000, 42, title, size=27, color=INK, bold=True, lh=1.0)
    write(slide, 1064, 40, 152, 18, no, size=10, color=MUTED, bold=True,
          font=MONO, align=PP_ALIGN.RIGHT, spc=1.2)
    rule(slide, 64, 118, 1152, INK, 1.5)


def footer(slide, page):
    rule(slide, 64, 686, 1152, LINE2, 0.75)
    write(slide, 64, 694, 800, 14,
          '重庆科技大学 · 计算机科学与工程学院（人工智能学院） · 物联网工程（3+2）2023-01',
          size=8.5, color=MUTED)
    write(slide, 1040, 694, 176, 14, '李阳 2025520957 · %02d' % page, size=8.5,
          color=MUTED, font=MONO, align=PP_ALIGN.RIGHT, spc=0.6)
