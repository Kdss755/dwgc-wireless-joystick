from docx import Document
d = Document(r"D:\DWGC\项目问题与解决记录.docx")
for r in d.tables[0].rows[1:]:
    print(r.cells[0].text.strip().replace("\u3000"," "), "|", r.cells[1].text.strip()[:46])
