import zipfile
x = zipfile.ZipFile(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx").read("word/document.xml").decode("utf-8")
i = x.find("<wp:inline")
print(x[max(0,i-1200):i+80])
