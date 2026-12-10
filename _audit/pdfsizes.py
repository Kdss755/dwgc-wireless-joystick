import pymupdf
pdf = pymupdf.open(r"D:\DWGC\_audit\cur.pdf")
for pno in (1, 6):
    d = pdf[pno].get_text("dict")
    sizes = {}
    for b in d["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                t = s["text"].strip()
                if not t: continue
                sizes.setdefault(round(s["size"],1), []).append(t[:18])
    for k, v in sorted(sizes.items(), reverse=True):
        print("p%d size=%.1f n=%d %s" % (pno+1, k, len(v), v[:3]))
