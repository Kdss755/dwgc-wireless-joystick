# -*- coding: utf-8 -*-
import json
from pathlib import Path

import fitz

d = json.loads(Path(r"D:\DWGC\_fmt\pdf.json").read_text(encoding="utf-8"))
pdf = d["data"]["command_result"]["file_path"]
out = Path(r"D:\DWGC\_fmt\pages")
out.mkdir(exist_ok=True)
doc = fitz.open(pdf)
print("pages", doc.page_count)
for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=110)
    pix.save(out / f"p{i+1:02d}.png")
print("saved to", out)
