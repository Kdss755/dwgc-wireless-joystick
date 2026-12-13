# -*- coding: utf-8 -*-
import zipfile
from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
path = r"D:\DWGC\_fmt\probe.docx"
with zipfile.ZipFile(path) as z:
    root = etree.fromstring(z.read("word/document.xml"))
body = root.find(W + "body")
kids = list(body)
for i, c in enumerate(kids):
    txt = "".join(c.itertext())[:20]
    print(i, etree.QName(c).localname, "|", txt)
print("----- 定位 ch2 前的段落 -----")
for i, c in enumerate(kids):
    if etree.QName(c).localname == "tbl" and "2.本课题" in "".join(c.itertext()):
        for j in (i - 3, i - 2, i - 1):
            print("### kid", j)
            print(etree.tostring(kids[j], pretty_print=True, encoding="unicode")[:3000])
        break
