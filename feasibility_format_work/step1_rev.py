# -*- coding: utf-8 -*-
"""修订版：封面去表格化（固定下线版）、数据表三线表化、字号统一、参考文献重排与去手工编号。"""
import json
import re
from docx import Document
from docx.shared import Pt, Twips
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

TARGET = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
OUT = r"D:\DWGC\feasibility_format_work\anchors.json"

CN = '宋体'
EN = 'Times New Roman'
LINE_END = 8672
NAME_END = 4200
GAP = '\u3000'


def set_font(run, size=12.0, bold=None, underline=None, east=CN, ascii_f=EN):
    run.font.name = ascii_f
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn('w:ascii'), ascii_f)
    rFonts.set(qn('w:hAnsi'), ascii_f)
    rFonts.set(qn('w:eastAsia'), east)
    rFonts.set(qn('w:cs'), ascii_f)
    if bold is not None:
        run.font.bold = bold
    if underline is not None:
        run.font.underline = underline
    run.font.size = Pt(size)
    rPr = run._element.get_or_add_rPr()
    sz = rPr.find(qn('w:sz'))
    if sz is not None:
        old = rPr.find(qn('w:szCs'))
        if old is not None:
            rPr.remove(old)
        szcs = OxmlElement('w:szCs')
        szcs.set(qn('w:val'), str(int(size * 2)))
        sz.addnext(szcs)


TBLPR_ORDER = [
    'w:tblStyle', 'w:tblpPr', 'w:tblOverlap', 'w:bidiVisual',
    'w:tblStyleRowBandSize', 'w:tblStyleColBandSize', 'w:tblW', 'w:jc',
    'w:tblCellSpacing', 'w:tblInd', 'w:tblBorders', 'w:shd', 'w:tblLayout',
    'w:tblCellMar', 'w:tblLook', 'w:tblCaption', 'w:tblDescription',
]

TCPR_ORDER = [
    'w:cnfStyle', 'w:tcW', 'w:gridSpan', 'w:hMerge', 'w:vMerge', 'w:tcBorders',
    'w:shd', 'w:noWrap', 'w:tcMar', 'w:textDirection', 'w:tcFitText',
    'w:vAlign', 'w:hideMark',
]


def tblpr_insert(tblPr, new_el, order):
    order = [qn(t) for t in order]
    idx = order.index(new_el.tag)
    for child in list(tblPr):
        if child.tag in order and order.index(child.tag) > idx:
            child.addprevious(new_el)
            return
    tblPr.append(new_el)


def make_border(tag, val, sz=8, color='000000'):
    el = OxmlElement(tag)
    el.set(qn('w:val'), val)
    if val == 'none':
        el.set(qn('w:sz'), '0')
        el.set(qn('w:space'), '0')
        el.set(qn('w:color'), 'auto')
    else:
        el.set(qn('w:sz'), str(sz))
        el.set(qn('w:space'), '0')
        el.set(qn('w:color'), color)
    return el


def three_line_table(tbl):
    tblPr = tbl._element.tblPr
    for old in tblPr.findall(qn('w:tblBorders')):
        tblPr.remove(old)
    borders = OxmlElement('w:tblBorders')
    borders.append(make_border('w:top', 'single', 12))
    borders.append(make_border('w:left', 'none'))
    borders.append(make_border('w:bottom', 'single', 12))
    borders.append(make_border('w:right', 'none'))
    borders.append(make_border('w:insideH', 'none'))
    borders.append(make_border('w:insideV', 'none'))
    tblpr_insert(tblPr, borders, TBLPR_ORDER)

    for ri, row in enumerate(tbl.rows):
        for cell in row.cells:
            tcPr = cell._tc.get_or_add_tcPr()
            for old in tcPr.findall(qn('w:shd')):
                tcPr.remove(old)
            for old in tcPr.findall(qn('w:tcBorders')):
                tcPr.remove(old)
            if ri == 0:
                tcb = OxmlElement('w:tcBorders')
                tcb.append(make_border('w:top', 'single', 12))
                tcb.append(make_border('w:bottom', 'single', 6))
                tcb.append(make_border('w:left', 'none'))
                tcb.append(make_border('w:right', 'none'))
                idx = TCPR_ORDER.index('w:tcBorders')
                placed = False
                for child in list(tcPr):
                    if child.tag in [qn(t) for t in TCPR_ORDER] and [qn(t) for t in TCPR_ORDER].index(child.tag) > idx:
                        child.addprevious(tcb)
                        placed = True
                        break
                if not placed:
                    tcPr.append(tcb)


def table_fonts(tbl):
    for row in tbl.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                pf = p.paragraph_format
                pf.space_before = Pt(0)
                pf.space_after = Pt(0)
                pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
                pf.line_spacing = Pt(20)
                for r in p.runs:
                    set_font(r, 12.0)


def new_para(doc, cols):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.left_indent = Twips(900)
    pf.right_indent = Twips(400)
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(46)
    for pos in cols:
        pf.tab_stops.add_tab_stop(Twips(pos), WD_TAB_ALIGNMENT.LEFT)
    return p


def tab(p):
    r = p.add_run()
    r._element.append(OxmlElement('w:tab'))
    set_font(r, 14.0, bold=False, underline=True)


def text(p, s, underline=False, bold=True):
    r = p.add_run(s)
    set_font(r, 14.0, bold=bold, underline=underline)
    return r


def build_cover(doc, values):
    tbl_el = doc.tables[0]._element
    ps = []
    for label in ['题    目：', '学    院：', '专业班级：']:
        p = new_para(doc, [LINE_END])
        text(p, label, bold=True)
        text(p, GAP, underline=True, bold=False)
        text(p, values[label], underline=True)
        tab(p)
        ps.append(p)

    p = new_para(doc, [NAME_END, LINE_END])
    text(p, '学生姓名', bold=True)
    text(p, GAP, underline=True, bold=False)
    text(p, values['姓名'], underline=True)
    tab(p)
    text(p, '学号：', bold=True)
    text(p, GAP, underline=True, bold=False)
    text(p, values['学号'], underline=True)
    tab(p)
    ps.append(p)

    p = new_para(doc, [LINE_END])
    text(p, '指导教师：', bold=True)
    text(p, GAP, underline=True, bold=False)
    text(p, values['指导教师'], underline=True)
    tab(p)
    ps.append(p)

    for p in ps:
        tbl_el.addprevious(p._p)
    tbl_el.getparent().remove(tbl_el)
    return len(ps)


def main():
    doc = Document(TARGET)
    body = doc.element.body

    # 封面取值（来自原封面表格）
    cells = {row.cells[0].text.strip(): row.cells[1].text.strip() for row in doc.tables[0].rows}
    name_cell = cells.get('学生姓名：', '')
    m = re.search(r'学号[：:]\s*(\d+)', name_cell)
    values = {
        '题    目：': cells.get('题    目：', '').strip(),
        '学    院：': cells.get('学    院：', '').strip(),
        '专业班级：': cells.get('专业班级：', '').strip(),
        '姓名': name_cell.split('学号')[0].strip(),
        '学号': m.group(1) if m else '',
        '指导教师': cells.get('指导教师：', '').strip(),
    }

    # 1. 数据表三线表化 + 表内字号（跳过封面表与末尾意见表）
    data_tables = list(doc.tables)[1:-1]
    for tbl in data_tables:
        three_line_table(tbl)
        table_fonts(tbl)

    # 2. 图表题注字号
    for p in doc.paragraphs:
        if p._p.getparent() is not body:
            continue
        if re.match(r'^(表|图)\d+\.\d+', p.text.strip()):
            for r in p.runs:
                set_font(r, 12.0)

    # 3. 参考文献：解析、按首次出现顺序重排、去手工编号、字号统一
    paras = [p for p in doc.paragraphs if p._p.getparent() is body]
    ref_ps = [p for p in paras if re.match(r'^\[\d+\]\s', p.text)]
    assert len(ref_ps) == 15, len(ref_ps)
    text_by_old = {}
    for p in ref_ps:
        m2 = re.match(r'^\[(\d+)\]\s+(.*)$', p.text, re.S)
        text_by_old[int(m2.group(1))] = m2.group(2).strip()

    # 首次出现顺序
    order = []
    for p in paras:
        if re.match(r'^\[\d+\]', p.text.strip()):
            continue
        for r in p.runs:
            if r.font.superscript and re.fullmatch(r'(\[\d+\])+', (r.text or '').strip()):
                for n in re.findall(r'\[\d+\]', r.text):
                    k = int(n[1:-1])
                    if k not in order:
                        order.append(k)
    assert sorted(order) == list(range(1, 16)), order
    new_order = order
    old_to_new = {old: i + 1 for i, old in enumerate(new_order)}

    for p in ref_ps:
        old = int(re.match(r'^\[(\d+)\]', p.text).group(1))
        for r in list(p.runs):
            r._element.getparent().remove(r._element)
        r = p.add_run(text_by_old[old])
        set_font(r, 12.0, bold=False)

    els = {old: ref_ps[old - 1]._p for old in range(1, 16)}
    anchor = els[1].getprevious()
    for old in new_order:
        e = els[old]
        e.getparent().remove(e)
        anchor.addnext(e)
        anchor = e

    # 4. 封面重建
    n = build_cover(doc, values)
    doc.save(TARGET)

    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'order': new_order, 'map': old_to_new, 'refs': text_by_old},
                  f, ensure_ascii=False, indent=2)
    print('cover rows', n, 'tables converted', len(data_tables))
    print('order', new_order)


if __name__ == '__main__':
    main()
