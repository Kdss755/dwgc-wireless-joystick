# -*- coding: utf-8 -*-
"""把两个日期段落误加的 keep-next 改回 false。"""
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
root = etree.fromstring(("<root>" + d["data"]["document"]["content"] + "</root>").encode("utf-8"))

n = 0
for el in root.findall(".//p"):
    t = txt(el)
    if re.match(r"^2026年12月\d+日$", t):
        n += 1
        el.set("keep-next", "false")
        fn = WORK / f"dt{n}.xml"
        fn.write_text(etree.tostring(el, encoding="unicode"), encoding="utf-8")
        rr = cli(["+local-update", "--doc", TOKEN, "--command", "block_replace",
                  "--block-id", el.get("id"), "--content", f"@{fn.name}"])
        try:
            dd = json.loads(rr.stdout)
            print(t, dd.get("ok"), (dd["data"]["command_result"].get("new_revision_id") if dd.get("ok") else json.dumps(dd.get("error"), ensure_ascii=False)[:120]))
        except Exception:
            print(t, "RAW", (rr.stderr or "")[-150:])
