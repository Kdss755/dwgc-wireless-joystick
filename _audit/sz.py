import pymupdf
d = pymupdf.open(r"D:\DWGC\_audit\f_wps.pdf")
for pg, key in ((1,"本课题的目的"), (6,"本课题的任务"), (15,"完成本课题"), (18,"指导教师意见")):
    for b in d[pg].get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                if key in s["text"]:
                    print(pg+1, round(s["size"],1), s["font"], s["text"][:22])
