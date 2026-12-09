from docx import Document
from docx.oxml.ns import qn
d = Document(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx")
for t in d.tables:
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                s = p.text.strip()
                if s.startswith(("1.本课题","2.本课题","3.完成","指导教师意见")):
                    r = p.runs[0] if p.runs else None
                    sz = r.font.size.pt if (r and r.font.size) else None
                    print(repr(s[:16]), sz, r.font.bold if r else None, r.font.name if r else None, p.paragraph_format.line_spacing)
            break
        break
