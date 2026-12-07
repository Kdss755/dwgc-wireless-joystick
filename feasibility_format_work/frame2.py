import pymupdf as fitz
import numpy as np

def frame(path, pno, label):
    doc = fitz.open(path)
    pg = doc[pno-1]
    pix = pg.get_pixmap(dpi=300)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    g = img[:, :, :3].mean(axis=2).astype(float)
    dark = g < 200
    H, W = dark.shape
    s = 300/72.0
    rows = [i for i in range(H) if dark[i].sum() > 0.5*W]
    cols = [i for i in range(W) if dark[i].sum() > 0.5*H]
    def grp(a):
        out=[]
        for v in a:
            if out and v-out[-1][-1] <= 3: out[-1].append(v)
            else: out.append([v])
        return out
    print("===", label, "p%d" % pno)
    for gr in grp(rows):
        print("   H y=%.1fpt thick=%.2fpt" % (gr[0]/s, len(gr)/s))
    for gr in grp(cols):
        print("   V x=%.1fpt thick=%.2fpt" % (gr[0]/s, len(gr)/s))
    blocks=[b for b in pg.get_text("blocks") if b[4].strip()]
    print("   text x %.1f..%.1f y %.1f..%.1f" % (min(b[0] for b in blocks), max(b[2] for b in blocks), min(b[1] for b in blocks), max(b[3] for b in blocks)))
    # body-only text (exclude header/footer): blocks with y between 80 and 780
    body=[b for b in blocks if 80 < b[1] < 780]
    if body:
        print("   body x %.1f..%.1f y %.1f..%.1f" % (min(b[0] for b in body), max(b[2] for b in body), min(b[1] for b in body), max(b[3] for b in body)))

frame(r"D:\DWGC\feasibility_format_work\tpl_check.pdf", 3, "模板A")
frame(r"D:\DWGC\feasibility_format_work\report_check2.pdf", 3, "我的报告(新)")
