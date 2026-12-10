import pymupdf
pdf = pymupdf.open(r"D:\DWGC\_audit\cur.pdf")
def lines(pno):
    d = pdf[pno].get_text("dict")
    out = []
    for b in d["blocks"]:
        for l in b.get("lines", []):
            txt = "".join(s["text"] for s in l["spans"])
            if txt.strip():
                out.append((round(l["bbox"][1],1), round(l["bbox"][0],1), round(l["bbox"][2],1), txt[:20]))
    return out
for pno in (1,):
    ls = lines(pno)
    ys = [x[0] for x in ls]
    gaps = [round(ys[i+1]-ys[i],1) for i in range(len(ys)-1)]
    print("行间距(基线差) 众数", sorted(set(gaps), key=lambda v: -gaps.count(v))[:5])
    rights = [x[2] for x in ls if x[2]-x[1] > 200]
    print("行右边界分布", rights[:20])
