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
content = json.loads(r.stdout)["data"]["document"]["content"]
root = etree.fromstring(("<root>" + content + "</root>").encode("utf-8"))


def t(el):
    return "".join(el.itertext()).strip()


ps = root.findall(".//p")
for i, el in enumerate(ps):
    has_pb = el.find(".//page-break") is not None or el.get("page-break-before") == "true"
    if has_pb:
        print("PAGEBREAK at p", i, el.get("id"), el.get("page-break-before"), repr(t(el))[:40])

# 打印 2.2 标题前后 4 段信息
for i, el in enumerate(ps):
    if t(el).startswith("2.2 本课题") or re.match(r"^2\.2\s+本课题", t(el)):
        for j in range(max(0, i - 3), min(len(ps), i + 3)):
            e = ps[j]
            print(j, e.tag, e.get("id"), "pb=", e.get("page-break-before"), "keep=", e.get("keep-next"),
                  repr(t(e))[:40], [c.tag for c in e][:3])
        break
