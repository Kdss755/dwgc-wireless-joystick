import docx
from docx.oxml.ns import qn
import re

files = [
    r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统设计与实现（含技术指标）.docx",
    r"D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx",
]


def txt(el):
    return "".join(t.text or "" for t in el.iter(qn("w:t"))).strip()


for f in files:
    d = docx.Document(f)
    print("#####", f.split("\\")[-1])
    parts = []
    for p in d.paragraphs:
        if p.text.strip():
            parts.append(p.text.strip())
    for tb in d.tables:
        for tr in tb.rows:
            parts.append(" | ".join(c.text.strip() for c in tr.cells))
    for t in parts:
        if re.search(r"\d", t):
            print("  ", t[:180])
