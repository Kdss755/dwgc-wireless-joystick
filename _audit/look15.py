import pymupdf
pdf = pymupdf.open(r"D:\DWGC\_audit\cur.pdf")
p = pdf[13]
for b in p.get_text("blocks"):
    print(round(b[1]), round(b[3]), b[4].strip().replace("\n", " ")[:35])
print("---- drawings")
for d in p.get_drawings()[:0]:
    pass
ys = []
for d in p.get_drawings():
    r = d["rect"]
    ys.append((round(r.y0, 1), round(r.y1, 1), round(r.x0, 1), round(r.x1, 1)))
ys.sort()
for y in ys[-8:]:
    print(y)
