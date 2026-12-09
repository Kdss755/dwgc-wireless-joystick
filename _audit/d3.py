from docx import Document
from docx.oxml.ns import qn
d = Document(r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-模板版.docx")
def ptext(p):
    return "".join(t.text or "" for t in p._p.iter(qn("w:t"))).strip()
hits=[]
for t in d.tables:
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                s=ptext(p)
                if s.startswith(("1.本课题","3.完成","指导教师")):
                    hits.append(s[:20])
print(len(d.tables), hits)
