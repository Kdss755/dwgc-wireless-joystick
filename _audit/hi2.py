import pymupdf

pdf = pymupdf.open(r"D:\DWGC\_audit\cur.pdf")
p = pdf[10]
pix = p.get_pixmap(dpi=200, clip=pymupdf.Rect(110, 230, 540, 400))
pix.save(r"D:\DWGC\_audit\hi_arch.png")
p = pdf[10]
pix = p.get_pixmap(dpi=200, clip=pymupdf.Rect(110, 470, 540, 700))
pix.save(r"D:\DWGC\_audit\hi_flow.png")
print("ok")
