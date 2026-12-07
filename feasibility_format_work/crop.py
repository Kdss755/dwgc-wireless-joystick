import pymupdf as fitz
doc = fitz.open(r"D:\DWGC\feasibility_format_work\report_check2.pdf")
pg = doc[2]
clip = fitz.Rect(40, 40, 200, 130)
pix = pg.get_pixmap(dpi=400, clip=clip)
pix.save(r"D:\DWGC\feasibility_format_work\corner_new.png")
print("size", pix.width, pix.height)
