import pymupdf

pdf = pymupdf.open(r"D:\DWGC\_audit\cur.pdf")
for idx in (13, 14):
    p = pdf[idx]
    print("== page", idx + 1)
    bs = sorted(p.get_text("blocks"), key=lambda b: b[1])
    for b in bs[-4:]:
        print("  ", round(b[1]), round(b[3]), b[4].strip()[:40])
    ls = [round(d["rect"].y0, 1) for d in p.get_drawings() if d["rect"].height < 3 and d["rect"].width > 300]
    print("   long lines:", sorted(ls)[-3:])
