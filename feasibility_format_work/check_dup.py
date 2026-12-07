import pymupdf as fitz
from docx import Document
from docx.oxml.ns import qn
from lxml import etree

SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = Document(SRC)
for i, s in enumerate(d.sections):
    pgb = s._sectPr.findall(qn("w:pgBorders"))
    print("sect", i, "pgBorders count", len(pgb))
    for p in pgb:
        print("   ", etree.tostring(p, encoding="unicode")[-260:])

doc = fitz.open(r"D:\DWGC\feasibility_format_work\report_check2.pdf")
print("pages:", doc.page_count)
pg = doc[2]
pix = pg.get_pixmap(dpi=110)
pix.save(r"D:\DWGC\feasibility_format_work\new_p3.png")
print("saved png")
