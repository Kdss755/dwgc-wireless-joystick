from docx import Document
from docx.oxml.ns import qn
from lxml import etree
p = r"C:\Users\Admin\Downloads\吴英-2023442234-张崇溪-物联网23-02.docx"
d = Document(p)
body = d.element.body
instrs = ["".join(t.text or "" for t in it.iter(qn("w:t"))) for it in body.iter(qn("w:instrText"))]
print(instrs[:12])
bms = [(b.get(qn("w:id")), b.get(qn("w:name"))) for b in body.iter(qn("w:bookmarkStart"))]
print(bms[:12])
# 打印包含 bookmarks 的段落结构小样本
import re
xml = etree.tostring(body, encoding="unicode")
s = re.sub(r' xmlns:[a-zA-Z0-9]+="[^"]*"', '', xml)
i = s.find("bookmarkStart")
print(s[max(0,i-600):i+900])
