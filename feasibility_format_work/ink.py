import pymupdf as fitz
import numpy as np

def ink_width(path, pno, label):
    doc = fitz.open(path)
    pg = doc[pno-1]
    pix = pg.get_pixmap(dpi=400)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    g = img[:, :, :3].mean(axis=2).astype(float)
    scale = 400/72.0
    # vertical line: scan a row in the middle vertically, find dark run near expected x
    dark = g < 170
    rows = [i for i in range(dark.shape[0]) if dark[i].sum() > 0.5*dark.shape[1]]
    cols = [i for i in range(dark.shape[1]) if dark[i].sum() > 0.5*dark.shape[0]]
    print("===", label, "rows", rows[:6], "cols", cols[:6])
    def measure_col(x, ymid):
        seg = g[ymid-2:ymid+3, max(0,x-8):x+9].mean(axis=0)
        ink = np.clip((255.0 - seg)/255.0, 0, 1).sum()
        return ink/scale, seg
    if cols:
        x = cols[0]
        w, seg = measure_col(x, dark.shape[0]//2)
        print("  left vertical ink width = %.2f pt ; profile=%s" % (w, np.round(seg,0).astype(int).tolist()))
    if rows:
        y = rows[0]
        seg = g[max(0,y-8):y+9, dark.shape[1]//2].mean(axis=1)
        ink = np.clip((255.0-seg)/255.0,0,1).sum()/scale
        print("  top horizontal ink width = %.2f pt ; profile=%s" % (ink, np.round(seg,0).astype(int).tolist()))

ink_width(r"D:\DWGC\feasibility_format_work\tpl_check.pdf", 3, "模板A")
ink_width(r"D:\DWGC\feasibility_format_work\report_check.pdf", 3, "我的报告")
