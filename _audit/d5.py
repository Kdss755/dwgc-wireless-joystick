import zipfile, re
x = zipfile.ZipFile(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx").read("word/document.xml").decode("utf-8")
for m in re.finditer(r"<wp:(inline|anchor)", x):
    print(m.group(0), m.start())
for m in re.finditer(r"<w:drawing>", x):
    seg = x[m.start():m.start()+200]
    print(repr(seg[:160]))
