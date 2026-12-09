from docx import Document
from docx.oxml.ns import qn
d = Document(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx")
for p in d.paragraphs:
    t = p.text.strip()
    if t.startswith(("1.本课题","2.本课题","3.完成","指导教师意见")):
        r = p.runs[0] if p.runs else None
        print(repr(t[:14]), r.font.size, r.font.bold, r.font.name, p.paragraph_format.line_spacing, p.paragraph_format.alignment)
