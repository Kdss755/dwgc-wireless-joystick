# -*- coding: utf-8 -*-
"""给章/节标题与表题加“与下段同页”，避免标题孤悬页底。"""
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

head_re = re.compile(r"^\d+(\.\d+){0,2}\s*[\u4e00-\u9fa5]")
cap_re = re.compile(r"^表\s*\d+\.\d+")

targets = []
for el in root.findall(".//p"):
    t = txt(el)
    if not t or not el.get("id"):
        continue
    if head_re.match(t) and len(t) <= 30:
        targets.append(el)
    elif cap_re.match(t) and len(t) <= 40:
        targets.append(el)

print("targets", len(targets))
for n, el in enumerate(targets, 1):
    t = txt(el)
    el.set("keep-next", "true")
    fn = WORK / f"k{n:02d}.xml"
    fn.write_text(etree.tostring(el, encoding="unicode"), encoding="utf-8")
    r = cli(["+local-update", "--doc", TOKEN, "--command", "block_replace",
             "--block-id", el.get("id"), "--content", f"@{fn.name}"])
    try:
        dd = json.loads(r.stdout)
        ok = dd.get("ok")
        msg = dd["data"]["command_result"].get("new_revision_id") if ok else json.dumps(dd.get("error"), ensure_ascii=False)[:120]
    except Exception:
        ok, msg = False, (r.stderr or "")[-150:]
    print(n, ok, msg, t[:24])
