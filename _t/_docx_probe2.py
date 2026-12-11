from docx import Document
d = Document(r"D:\DWGC\项目问题与解决记录.docx")
t0 = d.tables[0]
print("=== 表0 行数", len(t0.rows))
for r in t0.rows[-3:]:
    print("---")
    for c in r.cells:
        print("  [", c.text.strip()[:70], "]")
print("=== 末行首单元格 runs ===")
c = t0.rows[-1].cells[0]
for p in c.paragraphs:
    print(" para style:", p.style.name, "align:", p.alignment)
    for r in p.runs:
        print("   run:", repr(r.text), "font:", r.font.name, r.font.size, "bold:", r.font.bold)
print("=== 表1 全部行首列 ===")
for r in d.tables[1].rows:
    print(" ", r.cells[0].text.strip(), "|", r.cells[1].text.strip()[:40])
print("=== 段落 11/12 ===")
for i in (11,12):
    p=d.paragraphs[i]
    print(i, repr(p.text), [ (r.text, r.font.name, r.font.size) for r in p.runs ])
