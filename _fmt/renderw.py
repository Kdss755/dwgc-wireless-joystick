# -*- coding: utf-8 -*-
import sys
from pathlib import Path

import pymupdf as fitz

src = sys.argv[1] if len(sys.argv) > 1 else r"D:\DWGC\_fmt\word.pdf"
out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(r"D:\DWGC\_fmt\wpages")
out.mkdir(exist_ok=True)
doc = fitz.open(src)
print("pages", doc.page_count)
for i, page in enumerate(doc):
    page.get_pixmap(dpi=100).save(out / f"w{i+1:02d}.png")
print(out)
