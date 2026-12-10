from docx import Document
p = r"D:\DWGC\项目可行性报告撰写要点要求(1).docx"
d = Document(p)
for para in d.paragraphs:
    t = para.text.strip()
    if t: print(t)
for tb in d.tables:
    for row in tb.rows:
        print(" | ".join(c.text.strip()[:40] for c in row.cells))
