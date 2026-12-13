# -*- coding: utf-8 -*-
import pymupdf
p=r"C:\Users\Admin\AppData\Local\Doubao\User Data\Default\DoubaoStorage\Aida\doubao-office\attachments\ae81b3c5-44c2-4e84-9973-4fab71fc3dad-1797141261304\canvas_full.pdf"
doc=pymupdf.open(p)
print('pages',doc.page_count)
for i,pg in enumerate(doc):
    t=pg.get_text().strip()
    print(i+1,len(t),repr(t[:40].replace('\n','|')))
