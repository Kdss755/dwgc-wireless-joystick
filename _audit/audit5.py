from docx import Document
from docx.oxml.ns import qn
import re

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def txt(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


paras = [p for p in body.iter(qn("w:p"))]
for i, p in enumerate(paras):
    t = txt(p).strip()
    if t in ("国外研究现状", "国内研究现状", "总结", "本课题目的及意义", "国内外研究现状分析") or t.startswith("国外研究") or t.startswith("国内研究"):
        print("HEAD", i, t)
        # 打印后续 3 段及其引用
        for j in range(i + 1, min(i + 4, len(paras))):
            tt = txt(paras[j]).strip()
            if not tt:
                continue
            cites = re.findall(r"\[(\d+)\]", tt)
            print("   ", j, cites, tt[:70])
