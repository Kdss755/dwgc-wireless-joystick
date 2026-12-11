from docx import Document
d = Document(r"D:\DWGC\项目问题与解决记录.docx")
print("段落数", len(d.paragraphs), "表格数", len(d.tables))
print("--- 前 18 段（样式|文本前 60 字）---")
for i,p in enumerate(d.paragraphs[:18]):
    t = p.text.strip()
    if t: print(i, "|", p.style.name, "|", t[:60])
for ti,tb in enumerate(d.tables):
    print("表%d: %d 行 x %d 列  样式=%s" % (ti, len(tb.rows), len(tb.columns), tb.style.name if tb.style else None))
    for r in tb.rows[:3]:
        print("   ", " | ".join(c.text.strip()[:28] for c in r.cells))
