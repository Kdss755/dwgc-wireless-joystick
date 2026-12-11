import docx

d = docx.Document(r"D:\DWGC\项目数据记录与理论对照.docx")
for i, tb in enumerate(d.tables):
    print("### table", i + 1)
    for tr in tb.rows[:14]:
        print("  ", " | ".join(c.text.strip()[:22] for c in tr.cells))
