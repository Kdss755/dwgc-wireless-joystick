import pymupdf

pdf = pymupdf.open(r"D:\DWGC\_audit\cur.pdf")
p = pdf[13]
lines = []
for d in p.get_drawings():
    r = d["rect"]
    if r.height < 3 and r.width > 300:
        lines.append((round(r.y0, 1), round(r.width, 1)))
lines.sort()
print(lines[-6:])
print("page h", p.rect.height)
