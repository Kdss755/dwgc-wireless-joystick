import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont

def page_png(pdf, pno, out, dpi=120):
    doc = fitz.open(pdf)
    pix = doc[pno-1].get_pixmap(dpi=dpi)
    pix.save(out)
    return Image.open(out).convert("RGB")

tpl = page_png(r"D:\DWGC\feasibility_format_work\tpl_check.pdf", 3, r"D:\DWGC\feasibility_format_work\cmp_tpl.png")
mine = page_png(r"D:\DWGC\feasibility_format_work\report_check2.pdf", 3, r"D:\DWGC\feasibility_format_work\cmp_mine.png")

h = max(tpl.height, mine.height)
gap = 40
label_h = 70
canvas = Image.new("RGB", (tpl.width + mine.width + gap*3, h + label_h + 40), "white")
canvas.paste(tpl, (gap, label_h))
canvas.paste(mine, (gap*2 + tpl.width, label_h))

font = ImageFont.truetype(r"C:\Windows\Fonts\simhei.ttf", 40)
d = ImageDraw.Draw(canvas)
d.text((gap, 12), "模板（内容模板A）", font=font, fill=(20,20,20))
d.text((gap*2 + tpl.width, 12), "我的报告（已按模板收紧）", font=font, fill=(20,20,20))
# 画红线标出边框位置辅助对比 -> 不画，保持干净
canvas.save(r"D:\DWGC\feasibility_format_work\对比_模板_vs_报告.png")
print(canvas.size)
