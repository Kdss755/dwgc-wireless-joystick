import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont
b = fitz.open(r"D:\DWGC\feasibility_format_work\unified_doc.pdf")
out = r"D:\DWGC\feasibility_format_work\doc版_封面与末页.png"
imgs = []
for pno, tag in ((0, "doc 版 封面"), (17, "doc 版 末页（无外框）")):
    pix = b[pno].get_pixmap(dpi=95)
    imgs.append((Image.frombytes("RGB", (pix.width, pix.height), pix.samples), tag))
w, h = imgs[0][0].size
bar = 42
c = Image.new("RGB", (w*2+24, h+bar), "white")
for i,(im,tag) in enumerate(imgs):
    c.paste(im, (i*(w+24), bar))
d = ImageDraw.Draw(c)
f = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 22)
for i,(im,tag) in enumerate(imgs):
    d.text((i*(w+24)+8, 8), tag, fill="black", font=f)
c.save(out)
print(out, c.size)
