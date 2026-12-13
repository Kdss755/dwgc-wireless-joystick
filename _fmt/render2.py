# -*- coding: utf-8 -*-
import json
import sys
from pathlib import Path

import pymupdf as fitz

src = Path(r"D:\DWGC\_fmt\pdf2.json")
d = json.loads(src.read_text(encoding="utf-8"))
out = Path(r"D:\DWGC\_fmt\pages2")
out.mkdir(exist_ok=True)
doc = fitz.open(d["data"]["command_result"]["file_path"])
print("pages", doc.page_count)
for i, page in enumerate(doc):
    page.get_pixmap(dpi=110).save(out / f"p{i+1:02d}.png")
print(out)
