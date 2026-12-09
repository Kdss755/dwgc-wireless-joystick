import zipfile
p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx"
x = zipfile.ZipFile(p).read("word/document.xml").decode("utf-8")
import re
for m in re.finditer("wp:anchor", x):
    i = m.start()
    print("---", i)
    print(x[i:i+400].replace("><", ">\n<")[:800])
