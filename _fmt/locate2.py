# -*- coding: utf-8 -*-
import json
from pathlib import Path

import pymupdf as fitz

d = json.loads(Path(r"D:\DWGC\_fmt\pdf.json").read_text(encoding="utf-8"))
doc = fitz.open(d["data"]["command_result"]["file_path"])
keys = ["任务书条款", "字段", "信号", "类别", "参考文献", "方案类型"]
for i, page in enumerate(doc):
    t = page.get_text().replace(" ", "").replace("\u3000", "")
    hit = [k for k in keys if k in t]
    print(i + 1, len(t), hit, t[:40].replace("\n", "|"))
