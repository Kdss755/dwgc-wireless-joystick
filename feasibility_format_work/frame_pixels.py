import pymupdf as fitz
import numpy as np

def frame(path, pno, label):
    doc = fitz.open(path)
    pg = doc[pno-1]
    pix = pg.get_pixmap(dpi=200)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    g = img[:, :, :3].mean(axis=2)
    dark = g < 160
    H, W = dark.shape
    scale = 200/72.0
    rowsum = dark.sum(axis=1)
    colsum = dark.sum(axis=0)
    rows = [i for i in range(H) if rowsum[i] > 0.55*W]
    cols = [i for i in range(W) if colsum[i] > 0.55*H]
    def groups(a):
        out = []
        for v in a:
            if out and v - out[-1][-1] <= 2:
                out[-1].append(v)
            else:
                out.append([v])
        return [(gr[0], gr[-1], len(gr)) for gr in out]
    print("=== %s p%d  page=%.0fx%.0f pt  img=%dx%d" % (label, pno, pg.rect.width, pg.rect.height, W, H))
    print("  horizontal lines (start,end,thickness_px):", groups(rows))
    print("  vertical lines:", groups(cols))
    gs = groups(rows); gc = groups(cols)
    for st, en, tk in gs:
        print("   H line at y=%.1fpt  thickness=%.2fpt" % (st/scale, tk/scale))
    for st, en, tk in gc:
        print("   V line at x=%.1fpt  thickness=%.2fpt" % (st/scale, tk/scale))
    # text extents in pt
    blocks = pg.get_text("blocks")
    bb = [b for b in blocks if b[4].strip()]
    xs0 = min(b[0] for b in bb); xs1 = max(b[2] for b in bb)
    ys0 = min(b[1] for b in bb); ys1 = max(b[3] for b in bb)
    print("  text: x %.1f..%.1f  y %.1f..%.1f" % (xs0, xs1, ys0, ys1))

frame(r"D:\DWGC\feasibility_format_work\tpl_check.pdf", 3, "模板A")
frame(r"D:\DWGC\feasibility_format_work\report_check.pdf", 3, "我的报告")
