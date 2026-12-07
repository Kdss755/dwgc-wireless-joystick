import pymupdf as fitz, numpy as np
from PIL import Image
a = fitz.open(r"D:\DWGC\feasibility_format_work\report_check3.pdf")
b = fitz.open(r"D:\DWGC\feasibility_format_work\embed_test.pdf")
for pno, nm in ((1, "p1"), (18, "p18")):
    for doc, tag in ((a, "old"), (b, "new")):
        pix = doc[pno-1].get_pixmap(dpi=100)
        pix.save(r"D:\DWGC\feasibility_format_work\%s_%s.png" % (nm, tag))
    ia = np.array(Image.open(r"D:\DWGC\feasibility_format_work\%s_old.png" % nm).convert("L"))
    ib = np.array(Image.open(r"D:\DWGC\feasibility_format_work\%s_new.png" % nm).convert("L"))
    diff = (np.abs(ia.astype(int)-ib.astype(int)) > 60).astype(np.uint8)*255
    Image.fromarray(diff).save(r"D:\DWGC\feasibility_format_work\%s_diff.png" % nm)
    ys, xs = np.where(diff > 0)
    print(nm, "diff pixels:", len(ys), "bbox:", (xs.min(), ys.min(), xs.max(), ys.max()) if len(ys) else None)
