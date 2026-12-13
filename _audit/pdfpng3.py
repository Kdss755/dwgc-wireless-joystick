import pymupdf
doc = pymupdf.open(r"D:\DWGC\_audit\rev2.pdf")
print("pages", doc.page_count)
for i in range(doc.page_count):
    doc[i].get_pixmap(dpi=110).save(rf"D:\DWGC\_audit\r3_p{i+1}.png")
