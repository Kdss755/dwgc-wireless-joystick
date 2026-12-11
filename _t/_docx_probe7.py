from docx import Document
d = Document(r"D:\DWGC\项目问题与解决记录.docx")
for i,p in enumerate(d.paragraphs[14:28], start=14):
    print(i, "|", p.text.strip())
print("表0 行数", len(d.tables[0].rows))
