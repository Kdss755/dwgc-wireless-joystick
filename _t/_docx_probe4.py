from docx import Document
d = Document(r"D:\DWGC\项目问题与解决记录.docx")
print("段落数", len(d.paragraphs), "表格数", len(d.tables))
for i,p in enumerate(d.paragraphs[:40]):
    t=p.text.strip()
    if t:
        print(i, p.style.name, "|", t[:90])
print("--- 含版本/修订字样的段 ---")
for i,p in enumerate(d.paragraphs):
    t=p.text.strip()
    if any(k in t for k in ("v1.1","v1.2","v1.3","修订")) and i>15:
        print(i, p.style.name, "|", t[:110])
