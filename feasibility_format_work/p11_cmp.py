import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont
a = fitz.open(r"D:\DWGC\feasibility_format_work\unified.pdf")
b = fitz.open(r"D:\DWGC\feasibility_format_work\unified_doc.pdf")
out = r"D:\DWGC\feasibility_format_work\第11页_docx版vsdoc版.png"
imgs = []
for doc, tag in ((a, "docx 版 第11页"), (b, "doc 版 第11页")):
    pix = doc[10].get_pixmap(dpi=100)
    imgs.append((Image.frombytes("RGB", (pix.width, pix.height), pix.samples), tag))
w, h = imgs[0][0].size
bar = 42
canvas = Image.new("RGB", (w*2+24, h+bar), "white")
for i,(im,tag) in enumerate(imgs):
    canvas.paste(im, (i*(w+24), bar))
d = ImageDraw.Draw(canvas)
f = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 22)
for i,(im,tag) in enumerate(imgs):
    d.text((i*(w+24)+8, 8), tag, fill="black", font=f)
canvas.save(out)
print(out, canvas.size)
# 顺便看第7页文字块坐标差异
for pno in (6, 10):
    ta = a[pno].get_text("blocks")
    tb = b[pno].get_text("blocks")
    print("p%d block数 %d vs %d" % (pno+1, len(ta), len(tb)))
    for x, y in zip(ta, tb):
        if abs(x[1]-y[1]) > 3 or abs(x[0]-y[0]) > 3:
            print("   位移: %r -> %r" % ((round(x[0],1), round(x[1],1)), (round(y[0],1), round(y[1],1))))
