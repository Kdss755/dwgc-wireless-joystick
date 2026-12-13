# -*- coding: utf-8 -*-
"""取回整篇 XML，生成 5 张表的列宽调整版与 15 条参考文献的悬挂缩进版。"""
import json
import subprocess
from pathlib import Path

from lxml import etree

TOKEN = "zJz8OUVp9Fc5TFLT3XL0j9IFXEW"
WORK = Path(r"D:\DWGC\_fmt")
WORK.mkdir(exist_ok=True)

cmd = ["lark-cli", "docs", "+local-fetch", "--doc", TOKEN,
       "--scope", "full", "--detail", "full"]
p = subprocess.run(cmd, capture_output=True, encoding="utf-8", cwd=str(WORK), timeout=180)
if p.returncode != 0:
    print("FETCH FAIL", p.returncode)
    print(p.stdout[:2000])
    print(p.stderr[:2000])
    raise SystemExit(1)

res = json.loads(p.stdout)
content = res["data"]["document"]["content"]
(WORK / "full.xml").write_text(content, encoding="utf-8")
print("content bytes", len(content.encode("utf-8")))

root = etree.fromstring(("<root>" + content + "</root>").encode("utf-8"))

def text_of(el):
    return "".join(el.itertext()).strip()

tables = root.findall(".//table")
print("tables", len(tables))
for i, t in enumerate(tables):
    first_p = t.find(".//p")
    print(i, t.get("id"), repr(text_of(first_p)[:24]), "cols=", len(t.findall(".//col")))

# 列宽方案（px），合计 520，与版心（548 - 左右单元格边距）匹配
plan = {
    "方案类型": [97, 186, 124, 113],
    "信号": [90, 107, 96, 87, 140],
    "字段": [119, 87, 314],
    "任务书条款": [88, 166, 266],
    "类别": [87, 307, 126],
}
made = []
for t in tables:
    first = text_of(t.find(".//p"))
    for key, widths in plan.items():
        if first.startswith(key):
            cols = t.find(".//colgroup").findall("col")
            if len(cols) != len(widths):
                print("SKIP col mismatch", key, len(cols))
                continue
            for c, w in zip(cols, widths):
                c.set("width", str(w))
            fn = WORK / f"tbl_{key}.xml"
            fn.write_text(etree.tostring(t, encoding="unicode"), encoding="utf-8")
            made.append((key, t.get("id"), str(fn), sum(widths)))
            break
print("tables prepared", len(made))
for m in made:
    print("  ", m)

# 参考文献悬挂缩进
refs = []
for el in root.findall(".//p"):
    txt = text_of(el)
    if len(txt) > 6 and txt[0] == "[" and txt[1:3].isdigit() and "]" in txt[:6] and el.get("id"):
        refs.append(el)
print("refs found", len(refs))
ref_files = []
for n, el in enumerate(refs, 1):
    el.set("line-indent", "2ch")
    el.set("hanging-indent", "2ch")
    fn = WORK / f"ref_{n:02d}.xml"
    fn.write_text(etree.tostring(el, encoding="unicode"), encoding="utf-8")
    ref_files.append((el.get("id"), str(fn), text_of(el)[:18]))
for r in ref_files:
    print("  ", r)
