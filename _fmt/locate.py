# -*- coding: utf-8 -*-
import json
from pathlib import Path

import fitz

d = json.loads(Path(r"D:\DWGC\_fmt\pdf.json").read_text(encoding="utf-8"))
doc = fitz.open(d["data"]["command_result"]["file_path"])
keys = ["表 2.1", "表 2.2", "表 2.3", "表 3.1", "参考文献", "表 1.1"]
for i, page in enumerate(doc):
    t = page.get_text()
    hit = [k for k in keys if k in t]
    if hit:
        print(i + 1, hit)
