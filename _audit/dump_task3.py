# -*- coding: utf-8 -*-
import docx
lines=[]
for path in [r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统设计与实现（含技术指标）.docx",
             r"D:\DWGC\项目可行性报告撰写要点要求(1).docx"]:
    lines.append("="*70)
    lines.append(path)
    d = docx.Document(path)
    for p in d.paragraphs:
        if p.text.strip():
            lines.append(p.text.strip())
    for ti, t in enumerate(d.tables):
        lines.append(f"--- 表{ti+1} ---")
        for row in t.rows:
            lines.append(' | '.join(c.text.strip().replace('\n',' ') for c in row.cells))
open(r"D:\DWGC\_audit\task_dump.txt","w",encoding="utf-8").write("\n".join(lines))
print("done", len(lines))
