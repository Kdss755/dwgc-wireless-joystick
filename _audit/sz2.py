import pymupdf
d = pymupdf.open(r"D:\DWGC\_audit\f_wps.pdf")
for pg in (1, 6, 8):
    for b in d[pg].get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                t = s["text"].strip()
                if t.startswith(("1.1","2.2","2.2.1","2.1","1.本课题","2.本课题")):
                    print(pg+1, round(s["size"],1), s["font"], t[:20])
