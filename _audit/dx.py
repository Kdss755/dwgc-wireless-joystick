import zipfile, re
p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx"
z = zipfile.ZipFile(p)
x = z.read("word/document.xml").decode("utf-8")
print("anchor", x.count("wp:anchor"), "inline", x.count("wp:inline"))
i = x.find("<w:drawing")
print(x[i-600:i+900])
