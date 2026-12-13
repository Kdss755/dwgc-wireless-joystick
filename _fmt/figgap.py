# -*- coding: utf-8 -*-
import json
import re
import subprocess
from pathlib import Path

from lxml import etree

TOKEN = "zJz8OUVp9Fc5TFLT3XL0j9IFXEW"
WORK = Path(r"D:\DWGC\_fmt")

r = subprocess.run(["lark-cli", "docs", "+local-fetch", "--doc", TOKEN, "--scope", "full",
                    "--detail", "full"], capture_output=True, encoding="utf-8", timeout=180)
root = etree.fromstring(("<root>" + json.loads(r.stdout)["data"]["document"]["content"] + "</root>").encode("utf-8"))


def t(el):
    return "".join(el.itertext()).strip()


for cap in root.findall(".//p"):
    s = t(cap)
    if re.match(r"^图\s*2\.1", s):
        prev = cap.getprevious()
        pp = prev.getprevious() if prev is not None else None
        print("caption", cap.get("id"), s)
        for name, el in (("prev", prev), ("prev2", pp)):
            if el is None:
                continue
            print(" ", name, el.tag, el.get("id"), "text=", repr(t(el))[:60],
                  "height=", el.get("line-height"), "spacing-after=", el.get("spacing-after"),
                  "children=", [c.tag for c in el][:4])
