import docx
from docx.oxml.ns import qn
p = r"李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = docx.Document(p)
print("paras", len(d.paragraphs), "tables", len(d.tables))
idx=0
for ch in d.element.body.iterchildren():
    if ch.tag == qn('w:p'):
        txt = "".join(n.text or "" for n in ch.iter(qn('w:t')))
        print(idx, "P", repr(txt[:100]))
        idx+=1
    elif ch.tag == qn('w:tbl'):
        print(idx, "TABLE")
        idx+=1
