import pymupdf as fitz
import numpy as np

def measure(path, pno, label, yguess_pt):
    doc = fitz.open(path)
    pg = doc[pno-1]
    pix = pg.get_pixmap(dpi=400)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    g = img[:, :, :3].mean(axis=2).astype(float)
    scale = 400/72.0
    y = int(yguess_pt*scale)
    x = g.shape[1]//2
    seg = g[y-10:y+11, x]
    ink = np.clip((255.0-seg)/255.0, 0, 1).sum()/scale
    print("%s top border ink width = %.2f pt" % (label, ink))
    print("   profile:", np.round(seg,0).astype(int).tolist())

measure(r"D:\DWGC\feasibility_format_work\tpl_check.pdf", 3, "模板A", 91.8)
measure(r"D:\DWGC\feasibility_format_work\report_check.pdf", 3, "我的报告", 59.4)
