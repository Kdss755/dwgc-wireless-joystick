import pymupdf
for tag in ("wps","word"):
    d = pymupdf.open(r"D:\DWGC\_audit\f_%s.pdf" % tag)
    for i, p in enumerate(d):
        ims = p.get_images(full=True)
        if ims:
            print(tag, "page", i+1, [(x[2], x[3]) for x in ims])
