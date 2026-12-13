# -*- coding: utf-8 -*-
import json
import subprocess
from pathlib import Path

from lxml import etree

TOKEN = "zJz8OUVp9Fc5TFLT3XL0j9IFXEW"
WORK = Path(r"D:\DWGC\_fmt")

r = subprocess.run(["lark-cli", "docs", "+local-fetch", "--doc", TOKEN, "--scope", "full",
                    "--detail", "full"], capture_output=True, encoding="utf-8", timeout=180)
content = json.loads(r.stdout)["data"]["document"]["content"]
root = etree.fromstring(("<root>" + content + "</root>").encode("utf-8"))


def t(el):
    return "".join(el.itertext()).strip()


for tid in ["doxfuxCAF45Gz6Gy2GbD261N4aa", "doxXOh7z9z5hCMuxJxZ3EyA3mV8", "doxeJ9cLueypNO020xiyCjcDCmj"]:
    tbl = root.find(".//table[@id='%s']" % tid)
    if tbl is None:
        print("missing", tid)
        continue
    print("=== table", tid, dict(tbl.attrib))
    for tr in tbl.findall("./tr") + tbl.findall("./thead/tr") + tbl.findall("./tbody/tr"):
        print("  tr", dict(tr.attrib))
        for td in tr.findall("./td") + tr.findall("./th"):
            kids = [(c.tag, c.get("id"), repr(t(c))[:28]) for c in td]
            print("    cell", td.get("id"), "kids=", kids[:4])
            for c in td:
                if c.tag == "p":
                    print("      p attrs", dict(c.attrib))
