from docx import Document
from docx.oxml.ns import qn
p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = Document(p)
sects = d.sections
print("sections", len(sects))
for i, s in enumerate(sects):
    sp = s._sectPr
    print("--- sect", i, "children:", [c.tag.split('}')[1] for c in sp])
    print("   pgSz", sp.find(qn('w:pgSz')).attrib if sp.find(qn('w:pgSz')) is not None else None)
    xml = sp.xml
    print("   hasPGB", 'pgBorders' in xml)
# check heading fonts
for i in (0,1,2,3,20,102):
    par = d.paragraphs[i]
    print(i, par.style.name, [(r.text[:12], r.font.name) for r in par.runs][:4])
