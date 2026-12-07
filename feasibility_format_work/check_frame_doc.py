import pymupdf as fitz, numpy as np
p = r"D:\DWGC\feasibility_format_work\unified_doc.pdf"
d = fitz.open(p)
for pno in (2, 5, 16):
    pg = d[pno]
    pix = pg.get_pixmap(dpi=100)
    a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, 0]
    dark = a < 128
    cols = dark.sum(axis=0)
    rows = dark.sum(axis=1)
    # 找最左/最右的竖直长线
    left = [i for i in range(30) if cols[i] > pix.height*0.5]
    right = [i for i in range(pix.width-30, pix.width) if cols[i] > pix.height*0.5]
    top = [i for i in range(30) if rows[i] > pix.width*0.5]
    bot = [i for i in range(pix.height-40, pix.height) if rows[i] > pix.width*0.5]
    print("第%d页 竖线 x=%s/%s 横线 y=%s/%s" % (pno+1, left, right, top, bot))
