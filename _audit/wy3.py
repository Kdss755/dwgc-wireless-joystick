from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import re
p = r"C:\Users\Admin\Downloads\吴英-2023442234-张崇溪-物联网23-02.docx"
d = Document(p)
body = d.element.body
# 找带 refN 书签的段落
for b in body.iter(qn("w:bookmarkStart")):
    name = b.get(qn("w:name"))
    if name.startswith("ref"):
        p = b.getparent()
        s = etree.tostring(p, encoding="unicode")
        s = re.sub(r' xmlns:[a-zA-Z0-9]+="[^"]*"', '', s)
        print("###", name, s[:1200])
        break
