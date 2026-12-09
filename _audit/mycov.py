from docx import Document
d = Document(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版-三线表.docx")
for p in d.paragraphs[:20]:
    if p.text.strip(): print(repr(p.text.strip()[:50]))
print("---")
for t in d.tables[:1]:
    print(t.rows[0].cells[0].text[:80])
