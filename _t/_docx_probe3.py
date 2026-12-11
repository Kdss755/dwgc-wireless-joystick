from docx import Document
d = Document(r"D:\DWGC\项目问题与解决记录.docx")
t = d.tables[0]
r = t.rows[13]
print("=== 新行 13 全列 ===")
for i,c in enumerate(r.cells):
    print(i, "|", c.text.strip()[:120])
print("=== 表1 ===")
t1 = d.tables[1]
for row in t1.rows:
    print(" || ".join(c.text.strip()[:60] for c in row.cells))
