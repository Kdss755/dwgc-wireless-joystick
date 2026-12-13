# -*- coding: utf-8 -*-
import pymupdf
doc=pymupdf.open(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.pdf")
print('pages',doc.page_count)
for i,pg in enumerate(doc):
    h=pg.rect.height
    foot=[b[4].strip() for b in pg.get_text('blocks') if b[1]>h*0.90]
    t=pg.get_text().strip()
    print(i+1,foot,len(t))
    if i in (0,16): pg.get_pixmap(dpi=110).save(rf"D:\DWGC\_audit\f_p{i+1}.png")
