import docx
from docx.oxml.ns import qn

d = docx.Document(r"D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx")
print("paras", len(d.paragraphs), "tables", len(d.tables))
for ti, tb in enumerate(d.tables):
    print("### table", ti + 1, "rows", len(tb.rows), "cols", len(tb.columns))
    if len(tb.rows) > 40:
        for ri, r in enumerate(tb.rows):
            cells = [c.text.strip() for c in r.cells]
            print("R%02d:" % (ri + 1), " || ".join(cells))
