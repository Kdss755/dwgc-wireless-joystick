# -*- coding: utf-8 -*-
import zipfile
from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
path = r"D:\DWGC\_fmt\probe.docx"
with zipfile.ZipFile(path) as z:
    xml = z.read("word/document.xml")
root = etree.fromstring(xml)
body = root.find(W + "body")

# 顶层表格
tables = [c for c in body if c.tag == W + "tbl"]
print("top tables", len(tables))
for ti, tbl in enumerate(tables):
    first_txt = "".join(tbl.itertext())[:18]
    print("== T", ti, first_txt)
    for ri, tr in enumerate(tbl.findall(W + "tr")):
        trPr = tr.find(W + "trPr")
        props = {}
        if trPr is not None:
            props = {etree.QName(c).localname: c.get(W + "val") for c in trPr}
        txt = "".join(tr.itertext())[:16]
        print("   tr", ri, props, "|", txt)
