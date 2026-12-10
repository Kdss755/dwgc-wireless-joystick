import pymupdf

pdf = pymupdf.open(r"D:\DWGC\_audit\cur.pdf")
p = pdf[13]
for b in p.get_text("blocks"):
    t = b[4].strip().replace("\n", " ")
    if t and (t.startswith("表2.3") or "恢复时间" in t or "秒表" in t or "校验" in t):
        print(round(b[1]), round(b[3]), t[:40])
print("--- last blocks")
bs = sorted(p.get_text("blocks"), key=lambda b: b[1])
for b in bs[-3:]:
    print(round(b[1]), round(b[3]), b[4].strip()[:30])
