from docx import Document
p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = Document(p)
t = d.tables[-1]
txt = "\n".join(c.text for r in t.rows for c in r.cells)
print("含“综上所述”：", "综上所述" in txt)
print(txt[-260:])
import os, time
print("文件修改时间:", time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(p))))
