# -*- coding: utf-8 -*-
"""像素风表格：无竖线、硬边、表头实色块"""
from pptx.util import Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree
from deck_base import (px, rect, write, INK, MUTED, WHITE, SCHOOL, SCHOOL_D,
                       SCHOOL_T, LINE, LINE2, PAPER, TEAL, CN, MONO)


def _cell_borders(cell, color_hex, w_pt=0.75, sides=('B',)):
    tcPr = cell._tc.get_or_add_tcPr()
    for s in ('L', 'R', 'T', 'B'):
        tag = qn('a:ln%s' % s)
        el = tcPr.find(tag)
        if el is not None:
            tcPr.remove(el)
        ln = etree.SubElement(tcPr, tag)
        ln.set('w', str(int(w_pt * 12700)))
        ln.set('cap', 'flat')
        ln.set('cmpd', 'sng')
        ln.set('algn', 'ctr')
        if s in sides:
            fill = etree.SubElement(ln, qn('a:solidFill'))
            clr = etree.SubElement(fill, qn('a:srgbClr'))
            clr.set('val', color_hex)
        else:
            etree.SubElement(ln, qn('a:noFill'))
        # order matters: keep lnL,lnR,lnT,lnB before fill
    # move fill element to the end if present
    order = ['a:lnL', 'a:lnR', 'a:lnT', 'a:lnB', 'a:lnTlToBr', 'a:lnBlToTr',
             'a:cell3D', 'a:noFill', 'a:solidFill', 'a:gradFill', 'a:blipFill',
             'a:pattFill', 'a:grpFill', 'a:headers', 'a:extLst']
    children = list(tcPr)
    def key(el):
        for i, o in enumerate(order):
            if el.tag == qn(o):
                return i
        return 99
    for c in children:
        tcPr.remove(c)
    for c in sorted(children, key=key):
        tcPr.append(c)


def ptable(slide, x, y, colw, rows, row_h=30, fs=10.5, head_fs=10.5,
           header=True, header_fill=SCHOOL_D, header_color=WHITE,
           zebra=True, align=None, valign=MSO_ANCHOR.MIDDLE, pad=8,
           line_color=LINE2, first_col_bold=True, fs_map=None,
           header_h=None, anchor_left=True):
    nrow = len(rows)
    ncol = len(colw)
    total_w = sum(colw)
    shapes = slide.shapes.add_table(nrow, ncol, px(x), px(y), px(total_w),
                                    px(row_h * nrow))
    tbl = shapes.table
    tbl.first_row = False
    tbl.horz_banding = False
    tbl.vert_banding = False
    # 列宽
    for i, w in enumerate(colw):
        tbl.columns[i].width = px(w)
    for r in range(nrow):
        tbl.rows[r].height = px(header_h if (r == 0 and header and header_h) else row_h)

    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.margin_left = px(pad)
            cell.margin_right = px(pad)
            cell.margin_top = px(4)
            cell.margin_bottom = px(4)
            cell.vertical_anchor = valign
            if header and r == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = header_fill
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = (WHITE if (not zebra or r % 2 == 1) else PAPER)
            _cell_borders(cell, 'D9CABD', 0.75 if (r > 0) else 0.0)
            tf = cell.text_frame
            tf.word_wrap = True
            txt = val[0] if isinstance(val, tuple) else val
            ov = val[1] if isinstance(val, tuple) else {}
            p = tf.paragraphs[0]
            p.alignment = ov.get('align', (align[c] if align else PP_ALIGN.LEFT))
            p.line_spacing = 1.15
            lines = str(txt).split('\n')
            for i, seg in enumerate(lines):
                pp = p if i == 0 else tf.add_paragraph()
                pp.alignment = p.alignment
                pp.line_spacing = 1.15
                r_ = pp.add_run()
                r_.text = seg
                size = ov.get('size', (fs_map[c] if fs_map else fs) if not (header and r == 0) else head_fs)
                color = ov.get('color', header_color if (header and r == 0) else INK)
                bold = ov.get('bold', (header and r == 0) or (first_col_bold and c == 0))
                font = ov.get('font', CN)
                f = r_.font
                f.size = Pt(size)
                f.bold = bold
                f.color.rgb = color
                f.name = font
                rPr = r_._r.get_or_add_rPr()
                for tag in ('a:ea', 'a:cs'):
                    el = rPr.find(qn(tag))
                    if el is None:
                        el = etree.SubElement(rPr, qn(tag))
                    el.set('typeface', font)
    return tbl
