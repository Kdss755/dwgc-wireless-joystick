import pymupdf
for tag in ("fwps","fword"):
    pdf = pymupdf.open(r"D:\DWGC\_audit\g_%s.pdf" % tag)
    for i in range(pdf.page_count):
        t = pdf[i].get_text()
        for k in ("图2.1","图2.2","表1.1","表2.1","表2.2","表2.3","表3.1"):
            if k in t: print(tag, "p%d"% (i+1), k, "imgs", len(pdf[i].get_images()))
