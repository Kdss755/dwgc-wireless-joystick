p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx"
try:
    f = open(p, "r+b"); f.close(); print("writable")
except Exception as e:
    print("locked", e)
