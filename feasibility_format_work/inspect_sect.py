from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import re
SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = Document(SRC)
body = d.element.body
xml = etree.tostring(body.find(qn('w:sectPr')), encoding="unicode")
xml = re.sub(r'\sxmlns:[a-zA-Z0-9]+="[^"]*"', '', xml)
print(xml)
print("=== sect0 ===")
xml0 = etree.tostring(d.sections[0]._sectPr, encoding="unicode")
print(re.sub(r'\sxmlns:[a-zA-Z0-9]+="[^"]*"', '', xml0))
print("=== paragraph 123 XML ===")
els = list(body)
print(re.sub(r'\sxmlns:[a-zA-Z0-9]+="[^"]*"', '', etree.tostring(els[123], encoding="unicode")))
