import pymupdf as fitz, numpy as np
for tag, p in (("docx版", r"D:\DWGC\feasibility_format_work\unified.pdf"), ("doc版", r"D:\DWGC\feasibility_format_work\unified_doc.pdf")):
    d = fitz.open(p)
    print("==", tag)
    for pno in (2, 16, 17):
        pg = d[pno]
        dr = pg.get_drawings()
        # 找宽>页面80%、高>页面80%的矩形
        big = []
        for it in dr:
            r = it["rect"]
            if r.width > pg.rect.width*0.75 and r.height > pg.rect.height*0.75:
                big.append((round(r.width,1), round(r.height,1)))
        print("  第%d页: 绘图对象%d, 满页框%d %s" % (pno+1, len(dr), len(big), big[:2]))
        pix = pg.get_pixmap(dpi=150)
        a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, 0]
        # 在左侧 x=60..140 范围找最长竖线
        best = 0; bx = None
        for x in range(40, 160):
            c = int((a[:, x] < 200).sum())
            if c > best: best, bx = c, x
        print("      左侧最深竖线 x=%s 灰暗像素=%d (页高%d)" % (bx, best, pix.height))
