import docx

d = docx.Document(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统设计与实现（含技术指标）.docx")
for t in d.tables:
    for r in t.rows:
        for c in r.cells:
            txt = c.text
            if "技术指标" in txt or "任务要求" in txt:
                print("-----CELL-----")
                print(txt.strip())
