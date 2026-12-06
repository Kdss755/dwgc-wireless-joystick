"""把原理图 PDF 指定页渲染成 PNG，供放大查看引脚与网络标签的对应关系。

pdfplumber 抽出的是纯文本，丢失了连线关系；
PyMuPDF 能把页面画成位图，配合裁剪放大就能读出哪根线接哪个脚。

用法：
    python tools/render_sch.py 1 2                 # 第1页, 2倍缩放, 整页
    python tools/render_sch.py 1 6 100 200 500 600 # 第1页, 6倍, 裁剪矩形(pt)
"""

import sys
from pathlib import Path

import pymupdf

PDF = "d:/DWGC/已有资源/GEC-M4原理图2016-07-29.pdf"
OUT_DIR = Path("d:/DWGC/_prestudy/sch_png")

page_no = int(sys.argv[1]) if len(sys.argv) > 1 else 1
zoom = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0

doc = pymupdf.open(PDF)
page = doc[page_no - 1]
print(f"page {page_no} rect = {page.rect}")

clip = None
if len(sys.argv) >= 7:
    x0, y0, x1, y1 = (float(v) for v in sys.argv[3:7])
    clip = pymupdf.Rect(x0, y0, x1, y1)
    print(f"clip = {clip}")

mat = pymupdf.Matrix(zoom, zoom)
pix = page.get_pixmap(matrix=mat, clip=clip, alpha=False)

OUT_DIR.mkdir(parents=True, exist_ok=True)
suffix = "full" if clip is None else f"crop_{int(clip.x0)}_{int(clip.y0)}"
out = OUT_DIR / f"p{page_no}_{suffix}_x{zoom:g}.png"
pix.save(str(out))
print(f"saved {out}  ({pix.width}x{pix.height})")
