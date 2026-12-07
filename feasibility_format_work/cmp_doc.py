import pymupdf as fitz, numpy as np
from PIL import Image
a = fitz.open(r"D:\DWGC\feasibility_format_work\unified.pdf")
b = fitz.open(r"D:\DWGC\feasibility_format_work\unified_doc.pdf")
print("页数:", a.page_count, b.page_count)
fonts = set()
for p in b:
    for f in p.get_fonts(): fonts.add(f[3])
print("doc 版字体:", sorted(fonts))
td = 0
for i in range(a.page_count):
    if a[i].get_text() != b[i].get_text():
        td += 1
        print("  文字不同: p%d" % (i+1))
print("文字差异页数:", td)
for i in range(a.page_count):
    pa, pb = a[i].get_pixmap(dpi=80), b[i].get_pixmap(dpi=80)
    ia = np.frombuffer(pa.samples, dtype=np.uint8).reshape(pa.height, pa.width, pa.n)
    ib = np.frombuffer(pb.samples, dtype=np.uint8).reshape(pb.height, pb.width, pb.n)
    if ia.shape != ib.shape:
        print("  p%d 尺寸不同 %s vs %s" % (i+1, ia.shape, ib.shape)); continue
    d = np.abs(ia.astype(int)-ib.astype(int)).mean()
    if d > 0.2: print("  像素差 p%d: %.2f" % (i+1, d))
# 边框与末页检查：取第3页与第18页角部像素
print("完成")
