from docx import Document
d = Document(r"D:\DWGC\项目问题与解决记录.docx")
print("=== 表3（文件索引）===")
for row in d.tables[2].rows:
    print(" || ".join(c.text.strip()[:70] for c in row.cells))
print("=== 40 以后段落 ===")
for i,p in enumerate(d.paragraphs):
    if i>=40 and p.text.strip():
        print(i, p.style.name, "|", p.text.strip()[:80])
