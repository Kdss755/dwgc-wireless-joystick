from docx import Document
p=r"D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx"
d=Document(p)
keys=["v0.9.48","90 mV","6.2%","4.8","EMA","单级","一阶低通","默认 5%","默认死区","M6","M8"]
print("PARAS")
for i,par in enumerate(d.paragraphs):
    t=par.text
    if any(k in t for k in keys):
        print(i,repr(t[:240]))
print("TABLES")
for ti,tb in enumerate(d.tables):
    for ri,row in enumerate(tb.rows):
        txt=" | ".join(c.text.replace("\n"," ") for c in row.cells)
        if any(k in txt for k in keys):
            print(ti,ri,repr(txt[:360]))
