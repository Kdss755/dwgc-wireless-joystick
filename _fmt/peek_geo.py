# -*- coding: utf-8 -*-
import json
from pathlib import Path

d = json.loads(Path(r"D:\DWGC\_fmt\geo.json").read_text(encoding="utf-8"))
occ = d["data"]["command_result"]["occurrences"]
print("occ count", len(occ))
print("top keys", list(d["data"].keys()))
print("revision", d["data"].get("document"))
o = occ[0]
print("occ keys", list(o.keys()))
ucb = o.get("update_context_base")
print("ucb", json.dumps(ucb, ensure_ascii=False, indent=1)[:1200])
print("col widths", o.get("column_widths"))
print("rows", o.get("row_heights"))
