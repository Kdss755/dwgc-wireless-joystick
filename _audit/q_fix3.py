import docx

SRC = r"D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx"
OLD = "2%—10% 可调，默认 5%（任务书底线区间）"
NEW = "2%—10% 可调，验收默认 5%（任务书底线区间；固件当前 3.6%，验收前调到 5%）"

d = docx.Document(SRC)
cell = d.tables[0].rows[6].cells[3]
p = cell.paragraphs[0]
if OLD in p.text:
    for r in p.runs:
        if OLD in r.text:
            r.text = r.text.replace(OLD, NEW)
            break
    else:
        merged = p.text.replace(OLD, NEW)
        p.runs[0].text = merged
        for r in p.runs[1:]:
            r.text = ""
    print("M6 已更新:", p.text)
d.save(SRC)
