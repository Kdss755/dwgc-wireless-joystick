from docx import Document
from docx.oxml.ns import qn
from lxml import etree
SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = Document(SRC)
for i, s in enumerate(d.sections):
    h = s.header
    print("sect", i, "header text:", [p.text for p in h.paragraphs][:3])
    for p in h.paragraphs:
        pPr = p._p.find(qn("w:pPr"))
        if pPr is not None:
            pbdr = pPr.find(qn("w:pBdr"))
            if pbdr is not None:
                print("   para border:", etree.tostring(pbdr, encoding="unicode")[-200:])
    print("   linked:", h.is_linked_to_previous)
