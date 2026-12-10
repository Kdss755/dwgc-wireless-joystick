from docx import Document
from docx.oxml.ns import qn

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
for ti, t in enumerate(d.tables):
    print("T", ti, "rows", len(t.rows), "cols", len(t.columns))
print()
for ti in (1, 3, 4):
    t = d.tables[ti]
    tr = t.rows[-1]._tr
    print("=== table", ti, "last row xml")
    print(tr.xml[:2000])
