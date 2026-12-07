import copy, shutil, os
from docx import Document
from docx.oxml.ns import qn
from lxml import etree

SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
BAK = r"D:\DWGC\_backup\可行性报告_修订版_末页拆节前_20261207.docx"
os.makedirs(os.path.dirname(BAK), exist_ok=True)
shutil.copy2(SRC, BAK)

d = Document(SRC)
body = d.element.body
els = list(body)
sectPr = body.find(qn('w:sectPr'))
tbl = d.tables[-1]._tbl
i = els.index(tbl)
prev = els[i-1]
print("prev element tag:", prev.tag.split('}')[1])
print("prev xml:", etree.tostring(prev, encoding="unicode")[:200])

# 1) 新建 A 节：复制当前末节（含边框），挂到末页前的空段落上
sectA = copy.deepcopy(sectPr)
pPr = prev.find(qn('w:pPr'))
if pPr is None:
    pPr = etree.SubElement(prev, qn('w:pPr'))
    prev.insert(0, pPr)
pPr.append(sectA)

# 2) 去掉该段落里的手动分页符（由分节符接管换页）
for br in prev.findall('.//' + qn('w:br')):
    if br.get(qn('w:type')) == 'page':
        r = br.getparent()
        r.remove(br)
        if r.getparent() is not None and len(r) == 0:
            r.getparent().remove(r)

# 3) 末节（最后一页）去掉页面边框与页码起始值，保持连续编号
pgb = sectPr.find(qn('w:pgBorders'))
if pgb is not None:
    sectPr.remove(pgb)
pnt = sectPr.find(qn('w:pgNumType'))
if pnt is not None:
    sectPr.remove(pnt)

d.save(SRC)
print("saved; sections now:")
d2 = Document(SRC)
print("count =", len(d2.sections))
for k, s in enumerate(d2.sections):
    has = s._sectPr.find(qn('w:pgBorders')) is not None
    print("  sect", k, "border:", has)
