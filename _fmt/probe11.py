# -*- coding: utf-8 -*-
import json
import re
import subprocess
from pathlib import Path

from lxml import etree

TOKEN = "zJz8OUVp9Fc5TFLT3XL0j9IFXEW"
WORK = Path(r"D:\DWGC\_fmt")


def cli(args):
    return subprocess.run(["lark-cli", "docs"] + args, capture_output=True,
                          encoding="utf-8", cwd=str(WORK), timeout=180)


def txt(el):
    return "".join(el.itertext()).strip()


r = cli(["+local-fetch", "--doc", TOKEN, "--scope", "full", "--detail", "full"])
d = json.loads(r.stdout)
content = d["data"]["document"]["content"]
root = etree.fromstring(("<root>" + content + "</root>").encode("utf-8"))

for el in root.findall(".//p"):
    t = txt(el)
    if t.startswith("1.1 ") or re.match(r"^2026年12月", t):
        parent = el.getparent()
        print("TEXT", t[:20], "id", el.get("id"), "parent", parent.tag, parent.get("id"),
              "attrs", dict(el.attrib))
