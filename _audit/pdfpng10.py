# -*- coding: utf-8 -*-
import pymupdf
doc=pymupdf.open(r"D:\DWGC\_audit\rev9.pdf")
print('pages',doc.page_count)
for i,pg in enumerate(doc):
    h=pg.rect.height
    foot=[b[4].strip() for b in pg.get_text('blocks') if b[1] > h*0.90]
    t=pg.get_text().strip()
    print(i+1, foot, len(t), repr(t[:28].replace('\n','|')))
    pg.get_pixmap(dpi=110).save(rf"D:\DWGC\_audit\v9_p{i+1}.png")
