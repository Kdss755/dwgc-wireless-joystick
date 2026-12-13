# -*- coding: utf-8 -*-
"""给 2.2 标题加段前分页（正则匹配，容忍多空格）。"""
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


r = cli(["+local-fetch", "--doc", TOKEN, "--scope", "full", "--detail", "full"])
root = etree.fromstring(("<root>" + json.loads(r.stdout)["data"]["document"]["content"] + "</root>").encode("utf-8"))

hit = 0
for el in root.findall(".//p"):
    t = "".join(el.itertext()).strip()
    if re.match(r"^2\.2\s*本课题的重点内容$", t):
        hit += 1
        print("found", el.get("id"), dict(el.attrib).get("page-break-before"))
        el.set("page-break-before", "true")
        fn = WORK / "pb22.xml"
        fn.write_text(etree.tostring(el, encoding="unicode"), encoding="utf-8")
        rr = cli(["+local-update", "--doc", TOKEN, "--command", "block_replace",
                  "--block-id", el.get("id"), "--content", f"@{fn.name}"])
        d = json.loads(rr.stdout)
        print(d.get("ok"), d.get("error") or d["data"]["command_result"].get("new_revision_id"))
print("hit", hit)
