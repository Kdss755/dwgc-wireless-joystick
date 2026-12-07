import pymupdf as fitz, numpy as np
from PIL import Image, ImageDraw, ImageFont
base = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.pdf"
new  = r"D:\DWGC\feasibility_format_work\unified.pdf"
out  = r"D:\DWGC\feasibility_format_work\封面_原版vs统一字体.png"
imgs = []
for p, tag in ((base, "原版（宋体+黑体+隶书+楷体）"), (new, "统一字体版（宋体+黑体+Times New Roman）")):
    pix = fitz.open(p)[0].get_pixmap(dpi=110)
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    imgs.append((im, tag))
w, h = imgs[0][0].size
bar = 46
canvas = Image.new("RGB", (w*2 + 30, h + bar), "white")
for i, (im, tag) in enumerate(imgs):
    canvas.paste(im, (i*(w+30), bar))
d = ImageDraw.Draw(canvas)
try:
    f = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 24)
except Exception:
    f = ImageFont.load_default()
for i, (im, tag) in enumerate(imgs):
    d.text((i*(w+30)+8, 10), tag, fill="black", font=f)
canvas.save(out)
print("保存", out, canvas.size)
