from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import re
p = r"C:\Users\Admin\Downloads\吴英-2023442234-张崇溪-物联网23-02.docx"
d = Document(p)
print("paras", len(d.paragraphs))
# 找参考文献
for i, para in enumerate(d.paragraphs):
    if "参考文献" in para.text:
        print("REF HEAD at", i, repr(para.text[:30]))
        for j in range(i, min(i+6, len(d.paragraphs))):
            print(" ", j, repr(d.paragraphs[j].text[:60]))
        break
xml = etree.tostring(d.element.body, encoding="unicode")
print("fldSimple", xml.count("fldSimple"), "instrText", xml.count("instrText"), "bookmarkStart", xml.count("bookmarkStart"))
m = re.findall(r'instr="[^"]+"', xml)[:10]
print(m)
