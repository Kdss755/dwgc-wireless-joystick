import pymupdf as fitz

def spans(path, pno, label, keys):
    doc = fitz.open(path)
    pg = doc[pno-1]
    d = pg.get_text("dict")
    print("===", label)
    for b in d["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                t = s["text"]
                for k in keys:
                    if k in t:
                        print("  key=%r font=%s size=%.1f flag=%d text=%r" % (k, s["font"], s["size"], s["flags"], t[:40]))

spans(r"D:\DWGC\feasibility_format_work\tpl_check.pdf", 3, "模板A", ["1.08", "1.1 本课题", "2.4"])
spans(r"D:\DWGC\feasibility_format_work\report_check.pdf", 3, "我的报告", ["1.1 本课题", "ESP32-S3", "12 位", "2.4 GHz"])
