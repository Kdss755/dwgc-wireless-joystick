# -*- coding: utf-8 -*-
import zipfile, os
from lxml import etree
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
p = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
print("size", os.path.getsize(p), "mtime", os.path.getmtime(p))
zin = zipfile.ZipFile(p)
doc = etree.fromstring(zin.read("word/document.xml"))
body = doc.find(W + "body")
for c in body:
    if etree.QName(c).localname == "tbl":
        rows = c.findall(W + "tr")
        txt = "".join(c.itertext())[:14]
        print("tbl rows=", len(rows), "|", txt)
