# -*- coding: utf-8 -*-
from lxml import etree
import zipfile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SRC = r"D:\DWGC\_fmt\merge_fix.docx"
zin = zipfile.ZipFile(SRC)
doc = etree.fromstring(zin.read("word/document.xml"))
body = doc.find(W + "body")


def path_of(el, root):
    parts = []
    cur = el
    while cur is not None and cur is not root:
        parts.append(etree.QName(cur).localname)
        cur = cur.getparent()
    return "/".join(reversed(parts))


for p in doc.iter(W + "p"):
    t = "".join(p.itertext())
    if t.startswith("注：“任务书底线") or t.startswith("注:"):
        print("NOTE path:", path_of(p, doc))
        print("text:", t[:40])
# 顶层结构
for i, c in enumerate(body):
    print(i, etree.QName(c).localname, "|", "".join(c.itertext())[:16])
