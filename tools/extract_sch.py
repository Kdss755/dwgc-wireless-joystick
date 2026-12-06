"""提取 GEC-M4 原理图 PDF 的文字层，供检索引脚分配。

pdfplumber 未安装，改用 pypdf 7.x。原理图是矢量 PDF，
网络标签与器件位号都在文字层里，能直接抽出来。

用法：python tools/extract_sch.py
输出：_prestudy/sch_text.txt
"""

from pathlib import Path

from pypdf import PdfReader

PDF = Path("d:/DWGC/已有资源/GEC-M4原理图2016-07-29.pdf")
OUT = Path("d:/DWGC/_prestudy/sch_text.txt")

reader = PdfReader(str(PDF))
print(f"pages = {len(reader.pages)}")

chunks = []
for i, page in enumerate(reader.pages, start=1):
    try:
        text = page.extract_text() or ""
    except Exception as exc:  # 单页失败不影响其余页
        text = f"<<extract failed: {exc}>>"
    chunks.append(f"\n===== PAGE {i} ({len(text)} chars) =====\n{text}")
    print(f"page {i}: {len(text)} chars")

OUT.write_text("".join(chunks), encoding="utf-8")
print(f"written -> {OUT}")
