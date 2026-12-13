# -*- coding: utf-8 -*-
import json
import subprocess
from pathlib import Path

from lxml import etree

TOKEN = "zJz8OUVp9Fc5TFLT3XL0j9IFXEW"
WORK = Path(r"D:\DWGC\_fmt")

r = subprocess.run(["lark-cli", "docs", "+local-fetch", "--doc", TOKEN, "--scope", "full",
                    "--detail", "full"], capture_output=True, encoding="utf-8", timeout=180)
root = etree.fromstring(("<root>" + json.loads(r.stdout)["data"]["document"]["content"] + "</root>").encode("utf-8"))

tbl = root.find(".//table[@id='doxXOh7z9z5hCMuxJxZ3EyA3mV8']")
for i, tr in enumerate(tbl.iter("tr")):
    print("TR", i, dict(tr.attrib))
    for td in tr:
        print("  CELL", td.get("id"))
        for c in list(td)[:6]:
            print("    ", c.tag, c.get("id"), repr("".join(c.itertext()))[:30])
            if c.tag == "p":
                print("       attrs", dict(c.attrib))
