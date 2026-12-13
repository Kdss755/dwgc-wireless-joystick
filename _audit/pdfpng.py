import pymupdf
doc = pymupdf.open(r"D:\DWGC\_audit\rev.pdf")
print("pages", doc.page_count)
for i in range(doc.page_count):
    pg = doc[i]
    pix = pg.get_pixmap(dpi=110)
    pix.save(rf"D:\DWGC\_audit\rev_p{i+1}.png")
print("ok")
