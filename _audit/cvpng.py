# -*- coding: utf-8 -*-
import pymupdf
p=r"C:\Users\Admin\AppData\Local\Doubao\User Data\Default\DoubaoStorage\Aida\doubao-office\attachments\ae81b3c5-44c2-4e84-9973-4fab71fc3dad-1797141261304\canvas_full.pdf"
doc=pymupdf.open(p)
for i in (0,13,14,15,16,17):
    doc[i].get_pixmap(dpi=100).save(rf"D:\DWGC\_audit\cv_p{i+1}.png")
print('ok')
