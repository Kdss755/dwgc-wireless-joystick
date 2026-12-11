from docx import Document
d = Document(r"D:\DWGC\项目问题与解决记录.docx")
for p in d.paragraphs:
    if p.style.name.lower().startswith("toc"):
        print(repr(p.text))
        print("   runs:", [r.text for r in p.runs])
        break
print("toc 段数", sum(1 for p in d.paragraphs if p.style.name.lower().startswith("toc")))
