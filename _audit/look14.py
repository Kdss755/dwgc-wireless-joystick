import pymupdf
pdf = pymupdf.open(r"D:\DWGC\_audit\cur.pdf")
p = pdf[13]
hs = []
for d in p.get_drawings():
    for it in d["items"]:
        if it[0] == "l":
            p1, p2 = it[1], it[2]
            if abs(p1.y - p2.y) < 0.5:
                hs.append((round(p1.y, 1), round(p1.x, 1), round(p2.x, 1), d.get("width")))
hs.sort()
for h in hs[-12:]:
    print(h)
print("page", p.rect)
