import pymupdf
pdf = pymupdf.open(r"D:\DWGC\_audit\cur.pdf")
for i in (11, 12, 13, 14):
    page = pdf[i]
    print("=== page", i + 1, "size", page.rect)
    ys = []
    for b in page.get_text("blocks"):
        xs, y0, x1, y1, txt = b[0], b[1], b[2], b[3], b[4].strip().replace("\n", " ")
        ys.append((round(y0), round(y1), txt[:40]))
    for y in ys[-6:]:
        print("  ", y)
