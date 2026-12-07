import pymupdf as fitz

def analyze(path, pno, label):
    doc = fitz.open(path)
    pg = doc[pno-1]
    W, H = pg.rect.width, pg.rect.height
    print("=== %s page %d  size=%.1f x %.1f pt (%.2f x %.2f cm)" % (label, pno, W, H, W/28.35, H/28.35))
    # find big rectangles among drawings
    best = []
    for d in pg.get_drawings():
        r = d["rect"]
        if r.width > W*0.5 and r.height > H*0.4:
            best.append((r, d.get("width"), d.get("color"), d.get("dashes")))
    for r, w, c, da in best:
        print("   frame rect: x0=%.1f y0=%.1f x1=%.1f y1=%.1f  lineWidth=%s color=%s" % (r.x0, r.y0, r.x1, r.y1, w, c))
    blocks = pg.get_text("blocks")
    xs0 = min(b[0] for b in blocks if b[4].strip())
    xs1 = max(b[2] for b in blocks if b[4].strip())
    ys0 = min(b[1] for b in blocks if b[4].strip())
    ys1 = max(b[3] for b in blocks if b[4].strip())
    print("   text bbox: %.1f, %.1f -> %.1f, %.1f" % (xs0, ys0, xs1, ys1))
    if best:
        r = best[0][0]
        print("   gap left=%.1fpt right=%.1fpt top=%.1fpt bottom=%.1fpt" % (xs0-r.x0, r.x1-xs1, ys0-r.y0, r.y1-ys1))
        print("   frame to page edge: L=%.1f R=%.1f T=%.1f B=%.1f (pt)" % (r.x0, W-r.x1, r.y0, H-r.y1))
    # header text (top block) info
    top = sorted(blocks, key=lambda b: b[1])[:2]
    for b in top:
        print("   top block y=%.1f text=%r" % (b[1], b[4].strip()[:20]))

analyze(r"D:\DWGC\feasibility_format_work\tpl_check.pdf", 3, "模板A")
analyze(r"D:\DWGC\feasibility_format_work\report_check.pdf", 3, "我的报告")
