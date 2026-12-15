# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pptx import Presentation
from pptx.util import Inches, Pt
from deck_base import write, rect, page_bg, INK, SCHOOL, SCHOOL_T, WHITE, MONO, CN

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
s = prs.slides.add_slide(prs.slide_layouts[6])
rect(s, 0, 0, 1280, 720, fill=WHITE)
fonts = ['Consolas', 'Cascadia Mono', 'Lucida Console', 'Arial', 'Bahnschrift', '思源黑体']
y = 20
for f in fonts:
    write(s, 20, y, 300, 20, f, size=11, color=INK, font=CN)
    write(s, 330, y, 300, 110, '01 Aa 33', size=84, color=SCHOOL, bold=True, font=f)
    y += 118
out = r'd:\DWGC\_ppt_work\probe_font.pptx'
prs.save(out)
print('ok')
