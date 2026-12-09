import pymupdf
d = pymupdf.open(r"D:\DWGC\_audit\f_wps.pdf")
p = d[10]
c = pymupdf.Rect(60, 20, 560, 260)
p.get_pixmap(dpi=150, clip=c).save(r"D:\DWGC\_audit\zoom_p11_top.png")
p7 = d[6]
p7.get_pixmap(dpi=110, clip=pymupdf.Rect(40,40,580,420)).save(r"D:\DWGC\_audit\zoom_p7_top.png")
print("ok")
