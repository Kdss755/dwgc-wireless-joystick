import pymupdf
d = pymupdf.open(r"D:\DWGC\_audit\f_wps.pdf")
d[6].get_pixmap(dpi=140, clip=pymupdf.Rect(60, 380, 570, 620)).save(r"D:\DWGC\_audit\zoom_p7_bot.png")
print("ok")
