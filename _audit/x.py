import pymupdf
d = pymupdf.open(r"D:\DWGC\_audit\f_tlwps.pdf")
p = d[4]
for b in p.get_text("dict")["blocks"]:
    for l in b.get("lines", []):
        for s in l["spans"]:
            t = s["text"].strip()
            if t in ("方案类型","典型实现","输出方","式","校准与","配置","主要局限") or t.startswith("协议封闭") or t.startswith("Xbox"):
                print(round(s["bbox"][0],1), round(s["bbox"][2],1), round(s["size"],1), t)
