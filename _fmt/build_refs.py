# -*- coding: utf-8 -*-
import re
from pathlib import Path
from lxml import etree

WORK = Path(r"D:\DWGC\_fmt")
content = (WORK / "full.xml").read_text(encoding="utf-8")
root = etree.fromstring(("<root>" + content + "</root>").encode("utf-8"))


def txt(el):
    return "".join(el.itertext()).strip()


refs = [el for el in root.findall(".//p") if re.match(r"^\[\d{1,2}\]", txt(el)) and el.get("id")]
print("refs", len(refs))
for n, el in enumerate(refs, 1):
    el.set("line-indent", "2ch")
    el.set("hanging-indent", "2ch")
    (WORK / f"ref_{n:02d}.xml").write_text(etree.tostring(el, encoding="unicode"), encoding="utf-8")
    print(n, el.get("id"), txt(el)[:24])
