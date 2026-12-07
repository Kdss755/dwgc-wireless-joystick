import re
from docx import Document
p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = Document(p)
print("paras", len(d.paragraphs), "tables", len(d.tables))
# find paragraphs mentioning 参考文献
for i, par in enumerate(d.paragraphs):
    if "参考文献" in par.text:
        print(i, repr(par.text[:60]), "runs", len(par.runs))
print("---- last 25 paragraphs ----")
for i, par in enumerate(d.paragraphs[-25:], start=len(d.paragraphs)-25):
    print(i, repr(par.text[:80]))
print("---- digit chars in body ----")
tot=0
for par in d.paragraphs:
    tot += len(re.findall(r"[0-9]", par.text))
print("body digits", tot)
