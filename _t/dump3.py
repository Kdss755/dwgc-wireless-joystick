import docx
from docx.oxml.ns import qn
p = r"李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = docx.Document(p)
out=[]
for ti,t in enumerate(d.tables):
    out.append(f"########## TABLE {ti} rows={len(t.rows)} cols={len(t.columns)} style={t.style.name if t.style else None}")
    for ri,row in enumerate(t.rows):
        cells=[]
        for c in row.cells:
            cells.append(c.text.replace("\n","\\n")[:40])
        out.append(f"  r{ri}: " + " | ".join(cells))
open('_t/tables.txt','w',encoding='utf-8').write("\n".join(out))
print("done")
