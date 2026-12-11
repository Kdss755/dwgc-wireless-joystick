import docx

d = docx.Document(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统设计与实现（含技术指标）.docx")
started = False
for p in d.paragraphs:
    t = p.text.strip()
    if t.startswith("四、") or t.startswith("四 "):
        started = True
    if t.startswith("五、") and started:
        break
    if started and t:
        print(t)
