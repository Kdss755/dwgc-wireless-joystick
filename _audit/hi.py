import pymupdf

pdf = pymupdf.open(r"D:\DWGC\_audit\cur.pdf")
for pno, name in ((6, "hi_p7"), (10, "hi_p11")):
    p = pdf[pno]
    pix = p.get_pixmap(dpi=170, clip=pymupdf.Rect(90, 380, 520, 800))
    pix.save(r"D:\DWGC\_audit\%s.png" % name)
    print(name, pix.width, pix.height)
