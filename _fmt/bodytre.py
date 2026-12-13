# -*- coding: utf-8 -*-
import zipfile
from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
path = r"D:\DWGC\_fmt\probe.docx"
with zipfile.ZipFile(path) as z:
    root = etree.fromstring(z.read("word/document.xml"))
body = root.find(W + "body")
for c in body:
    tag = etree.QName(c).localname
    txt = "".join(c.itertext())[:24].replace("\n", " ")
    print(tag, "|", txt)
    if tag == "tbl":
        tblPr = c.find(W + "tblPr")
        print("   tblPr:", etree.tostring(tblPr, pretty_print=False, encoding="unicode")[:900])
