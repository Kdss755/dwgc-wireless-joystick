import docx

d = docx.Document(r"D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx")
tb = d.tables[0]
for ri, r in enumerate(tb.rows):
    cells = [c.text.strip() for c in r.cells]
    print("R%02d" % (ri + 1), "|", " || ".join(cells))
