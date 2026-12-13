# -*- coding: utf-8 -*-
import pymupdf
doc=pymupdf.open(r"D:\DWGC\_audit\rev7.pdf")
for i,pg in enumerate(doc):
    h=pg.rect.height
    foot=[b[4].strip() for b in pg.get_text('blocks') if b[1] > h*0.90]
    print(i+1, foot)
