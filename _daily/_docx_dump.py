import sys, docx
p = sys.argv[1]
d = docx.Document(p)
print("段落数", len(d.paragraphs), "表数", len(d.tables))
for i, t in enumerate(d.tables):
    rows = len(t.rows); cols = len(t.columns)
    print(f"\n=== 表{i+1}  {rows}行 x {cols}列 ===")
    for j in range(min(rows, 4)):
        cells = [c.text.replace("\n", " ")[:28] for c in t.rows[j].cells]
        print("  ", " | ".join(cells))
    if rows > 4:
        print("   ...")
        for j in range(max(4, rows - 4), rows):
            cells = [c.text.replace("\n", " ")[:28] for c in t.rows[j].cells]
            print("  ", " | ".join(cells))
