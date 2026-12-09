from lxml import etree
from docx import Document
from docx.oxml.ns import qn

P = r"D:\DWGC\_audit\模板A.docx"
d = Document(P)
body = d.element.body
for i in (2, 4, 7, 8, 9, 10, 11, 17, 44):
    print("=====", i)
    print(etree.tostring(body[i], encoding="unicode")[:1500].replace("\n", ""))
