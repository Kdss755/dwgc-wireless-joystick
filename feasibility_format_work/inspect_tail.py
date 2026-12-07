from docx import Document
from docx.oxml.ns import qn
from lxml import etree
SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = Document(SRC)
body = d.element.body
els = list(body)
print("total elements", len(els))
for i, el in enumerate(els):
    tag = el.tag.split('}')[1]
    if i < len(els)-12: continue
    txt = ''.join(t.text or '' for t in el.iter(qn('w:t')))[:40]
    brk = 'PAGEBREAK' if el.findall('.//' + qn('w:br')) else ''
    sect = 'SECTPR' if (el.tag == qn('w:p') and el.find(qn('w:pPr')) is not None and el.find(qn('w:pPr')).find(qn('w:sectPr')) is not None) else ''
    print(i, tag, brk, sect, repr(txt))
print("---- final sectPr ----")
print(etree.tostring(body.find(qn('w:sectPr')), encoding="unicode")[:1200])
