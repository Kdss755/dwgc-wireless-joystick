import pymupdf
d = pymupdf.open(r"D:\DWGC\_audit\f_tlwps.pdf")
d[11].get_pixmap(dpi=170, clip=pymupdf.Rect(70, 690, 520, 800)).save(r"D:\DWGC\_audit\zoom_tl_bottom2.png")
print("ok")
