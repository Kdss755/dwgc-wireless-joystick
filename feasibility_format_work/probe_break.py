from docx import Document
from docx.oxml.ns import qn
p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = Document(p)
body = d.element.body
for i, el in enumerate(body):
    tag = el.tag.split('}')[1]
    if tag == 'p':
        pPr = el.find(qn('w:pPr'))
        has_sect = pPr is not None and pPr.find(qn('w:sectPr')) is not None
        txt = ''.join(t.text or '' for t in el.iter(qn('w:t')))
        if has_sect or i < 8:
            print(i, tag, "SECTPR" if has_sect else "", repr(txt[:50]))
    elif tag == 'tbl':
        print(i, tag)
