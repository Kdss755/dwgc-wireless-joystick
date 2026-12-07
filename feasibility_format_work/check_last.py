import pymupdf as fitz
import numpy as np
doc = fitz.open(r"D:\DWGC\feasibility_format_work\report_check3.pdf")
print("pages:", doc.page_count)
for pno in (3, 17, 18):
    pg = doc[pno-1]
    pix = pg.get_pixmap(dpi=100)
    img = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3].mean(axis=2)
    dark = img < 200
    H, W = dark.shape
    rows = [i for i in range(H) if dark[i].sum() > 0.5*W]
    cols = [i for i in range(W) if dark[i].sum() > 0.5*H]
    print("page", pno, "Hlines", len(rows), "Vlines", len(cols), "rows[:4]", rows[:4], "cols[:4]", cols[:4])
pg = doc[17]
pg.get_pixmap(dpi=110).save(r"D:\DWGC\feasibility_format_work\last_page_new.png")
print("saved")
