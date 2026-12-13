# -*- coding: utf-8 -*-
"""逐条给参考文献加悬挂缩进；每次写入前重新 fetch，避免书签 id 失效。"""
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


def prep(num):
    r = cli(["+local-fetch", "--doc", TOKEN, "--scope", "full", "--detail", "full"])
    d = json.loads(r.stdout)
    content = d["data"]["document"]["content"]
    root = etree.fromstring(("<root>" + content + "</root>").encode("utf-8"))
    target = None
    for el in root.findall(".//p"):
        if re.match(r"^\[%d\]" % num, txt(el)) and el.get("id"):
            target = el
            break
    if target is None:
        raise RuntimeError("ref %d not found" % num)
    target.set("line-indent", "2ch")
    target.set("hanging-indent", "2ch")
    fn = WORK / f"s{num:02d}.xml"
    fn.write_text(etree.tostring(target, encoding="unicode"), encoding="utf-8")
    return target.get("id"), fn.name


for num in range(2, 16):
    bid, fname = prep(num)
    r = cli(["+local-update", "--doc", TOKEN, "--command", "block_replace",
             "--block-id", bid, "--content", f"@{fname}"])
    try:
        d = json.loads(r.stdout)
        ok = d.get("ok")
        info = d["data"]["command_result"].get("new_revision_id") if ok else json.dumps(d.get("error"), ensure_ascii=False)[:150]
    except Exception:
        ok, info = False, (r.stderr or "")[-200:]
    if not ok:
        # 书签被前一笔写入重排，重取一次
        bid, fname = prep(num)
        r = cli(["+local-update", "--doc", TOKEN, "--command", "block_replace",
                 "--block-id", bid, "--content", f"@{fname}"])
        try:
            d = json.loads(r.stdout)
            ok = d.get("ok")
            info = d["data"]["command_result"].get("new_revision_id") if ok else json.dumps(d.get("error"), ensure_ascii=False)[:150]
        except Exception:
            ok, info = False, (r.stderr or "")[-200:]
    print(f"[{num}] ok={ok} {info}")
