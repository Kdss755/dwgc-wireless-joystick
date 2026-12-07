import pymupdf as fitz, numpy as np
from PIL import Image
base = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.pdf"
new  = r"D:\DWGC\feasibility_format_work\unified.pdf"
A, B = fitz.open(base), fitz.open(new)
print("页数:", A.page_count, B.page_count)
fonts = set()
for p in B:
    for f in p.get_fonts(): fonts.add(f[3])
print("统一字体版用到的字体:", sorted(fonts))
tot_text_diff = 0
for i in range(A.page_count):
    ta = A[i].get_text()
    tb = B[i].get_text()
    if ta != tb:
        tot_text_diff += 1
        print("  文字不同页:", i+1)
print("文字有差异的页数:", tot_text_diff)
# 逐页像素差
for i in range(A.page_count):
    pa = np.array(Image.frombytes("RGB", (A[i].get_pixmap(dpi=80).width, A[i].get_pixmap(dpi=80).height), A[i].get_pixmap(dpi=80).samples))
    pb = np.array(Image.frombytes("RGB", (B[i].get_pixmap(dpi=80).width, B[i].get_pixmap(dpi=80).height), B[i].get_pixmap(dpi=80).samples))
    d = np.abs(pa.astype(int)-pb.astype(int)).mean()
    if d > 0.3: print("  页面像素差 p%d: %.2f" % (i+1, d))
