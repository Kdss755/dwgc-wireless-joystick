"""按坐标导出原理图文字，用来精确配对「网络标签 ↔ 引脚号」。

原理图上同一行有三段文字：网络标签(左) / 引脚号(中) / 引脚复用名(右)。
按 y 坐标归组即可还原连接关系，比肉眼对图可靠。

用法：python tools/sch_spans.py [页码]
输出：_prestudy/sch_spans_p1.txt
"""

import sys
from pathlib import Path

import pymupdf

PDF = "d:/DWGC/已有资源/GEC-M4原理图2016-07-29.pdf"
OUT_DIR = Path("d:/DWGC/_prestudy")

page_no = int(sys.argv[1]) if len(sys.argv) > 1 else 1
doc = pymupdf.open(PDF)
page = doc[page_no - 1]

rows = []
for block in page.get_text("dict")["blocks"]:
    if block.get("type") != 0:
        continue
    for line in block["lines"]:
        for span in line["spans"]:
            text = span["text"].strip()
            if not text:
                continue
            x0, y0, x1, y1 = span["bbox"]
            rows.append((y0, y1, x0, x1, text))

rows.sort(key=lambda r: (round(r[0], 1), r[2]))

out = OUT_DIR / f"sch_spans_p{page_no}.txt"
with out.open("w", encoding="utf-8") as fh:
    for y0, y1, x0, x1, text in rows:
        fh.write(f"y={y0:7.1f}..{y1:7.1f} x={x0:7.1f}..{x1:7.1f} | {text}\n")

print(f"spans = {len(rows)}")
print(f"written -> {out}")
