# -*- coding: utf-8 -*-
import pymupdf
doc=pymupdf.open(r"D:\DWGC\_audit\rev7.pdf")
print('pages',doc.page_count)
for i,pg in enumerate(doc):
    pg.get_pixmap(dpi=110).save(rf"D:\DWGC\_audit\v7_p{i+1}.png")
    t=pg.get_text().strip()
    print(i+1,len(t),repr(t[:40].replace('\n','|')))
