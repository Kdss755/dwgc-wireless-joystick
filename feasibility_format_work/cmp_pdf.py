import pymupdf as fitz, numpy as np
a = fitz.open(r"D:\DWGC\feasibility_format_work\report_check3.pdf")
b = fitz.open(r"D:\DWGC\feasibility_format_work\embed_test.pdf")
print("pages", a.page_count, b.page_count)
maxd = 0
for i in range(min(a.page_count, b.page_count)):
    pa = a[i].get_pixmap(dpi=96); pb = b[i].get_pixmap(dpi=96)
    if (pa.width, pa.height) != (pb.width, pb.height):
        print("页", i+1, "尺寸不同"); continue
    ia = np.frombuffer(pa.samples, np.uint8).astype(int)
    ib = np.frombuffer(pb.samples, np.uint8).astype(int)
    d = np.abs(ia-ib).mean()
    maxd = max(maxd, d)
    if d > 0.5:
        print("页", i+1, "平均像素差 %.2f" % d)
print("最大平均像素差 %.3f" % maxd)
# 字体情况
fonts = set()
for i in range(min(3, b.page_count)):
    for f in b[i].get_fonts():
        fonts.add(f[3])
print("嵌入版前3页字体:", sorted(fonts)[:12])
fonts2 = set()
for i in range(min(3, a.page_count)):
    for f in a[i].get_fonts():
        fonts2.add(f[3])
print("原版前3页字体:", sorted(fonts2)[:12])
