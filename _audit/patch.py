import re, pathlib
p = pathlib.Path(r"D:\DWGC\_audit\finalize.py")
s = p.read_text(encoding="utf-8")
s = s.replace('OUT = r"D:\\DWGC\\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx"',
              'OUT = r"D:\\DWGC\\_audit\\three_line.docx"')
p.write_text(s, encoding="utf-8")
print("patched")
