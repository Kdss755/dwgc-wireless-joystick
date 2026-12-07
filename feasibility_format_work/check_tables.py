# -*- coding: utf-8 -*-
"""按三线表规范检查修订版中的表格。"""
import re
from docx import Document
from docx.oxml.ns import qn

TARGET = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
doc = Document(TARGET)
body = doc.element.body
paras = [p for p in doc.paragraphs if p._p.getparent() is body]

print('=== 页面 ===')
s = doc.sections[0]
print('page', s.page_width.twips, 'margins', s.left_margin.twips, s.right_margin.twips,
      'text width', s.page_width.twips - s.left_margin.twips - s.right_margin.twips)

print('=== 题注 ===')
for p in paras:
    t = p.text
    if re.match(r'^表\d+\.\d+', t.strip()):
        gap = re.match(r'^表\d+\.\d+(\s*)', t.strip()).group(1)
        print(repr(t.strip()[:26]), 'align=', p.alignment, 'gap_spaces=', len(gap),
              'before=', p.paragraph_format.space_before, 'after=', p.paragraph_format.space_after,
              'next_empty=', 0)

print('=== 表格 ===')
for i, t in enumerate(doc.tables):
    tblPr = t._element.tblPr
    w = tblPr.find(qn('w:tblW'))
    grid = [int(g.get(qn('w:w'))) for g in t._element.findall(qn('w:tblGrid') + '/' + qn('w:gridCol'))]
    b = tblPr.find(qn('w:tblBorders'))
    def bd(tag):
        el = b.find(qn(tag)) if b is not None else None
        if el is None:
            return 'none'
        return '%s/%s' % (el.get(qn('w:val')), el.get(qn('w:sz')))
    first_tc = t.rows[0].cells[0]._tc
    tcb = first_tc.find(qn('w:tcPr') + '/' + qn('w:tcBorders'))
    hdr = t.rows[0]._tr.find(qn('w:trPr'))
    tblheader = hdr is not None and hdr.find(qn('w:tblHeader')) is not None
    sizes, aligns, valigns = set(), set(), set()
    for row in t.rows:
        for c in row.cells:
            valigns.add(str(c.vertical_alignment))
            for p in c.paragraphs:
                aligns.add(str(p.alignment))
                for r in p.runs:
                    if r.text.strip():
                        sizes.add(round(r.font.size.pt, 1) if r.font.size else None)
    print('T%d' % (i + 1), 'rows', len(t.rows), 'cols', len(t.columns),
          'tblW', w.get(qn('w:w')) if w is not None else None,
          'grid_sum', sum(grid), 'grid_n', len(grid),
          '| top', bd('w:top'), 'bottom', bd('w:bottom'), 'insideH', bd('w:insideH'),
          'insideV', bd('w:insideV'), 'left', bd('w:left'), 'right', bd('w:right'),
          '| hdr_cell_borders', 'yes' if tcb is not None else 'no',
          'repeat_header', tblheader,
          '| sizes', sorted(x for x in sizes if x is not None), 'p_align', aligns, 'v_align', valigns)
