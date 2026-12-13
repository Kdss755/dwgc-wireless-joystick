# -*- coding: utf-8 -*-
import pymupdf, os
doc=pymupdf.open(r"D:\DWGC\_audit\rev3.pdf")
print('pages',doc.page_count)
for i,pg in enumerate(doc):
    pix=pg.get_pixmap(dpi=110)
    pix.save(rf"D:\DWGC\_audit\v3_p{i+1}.png")
    t=pg.get_text().strip()
    print(i+1, len(t), repr(t[:60].replace('\n','|')))
