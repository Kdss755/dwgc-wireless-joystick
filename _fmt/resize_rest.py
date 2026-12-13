# -*- coding: utf-8 -*-
"""剩余 4 张表整表宽度拉到 7800 twips（520px）。"""
import json
import subprocess
from pathlib import Path

TOKEN = "zJz8OUVp9Fc5TFLT3XL0j9IFXEW"
WORK = Path(r"D:\DWGC\_fmt")
TARGET_W = 7800

tables = [
    ("doxl6g1Y6hUo7jxhiREO57kLjcC", "表2.1"),
    ("dox0gPAiIADej7OC9ZwRH043x3h", "表2.2"),
    ("doxaNfcZpUPcDddtZjQIC8FPws6", "表2.3"),
    ("doxU545PCtUrY1bAYZhcWDoTS0O", "表3.1"),
]


def run(cmd):
    return subprocess.run(cmd, capture_output=True, encoding="utf-8", cwd=str(WORK), timeout=180)


for bid, label in tables:
    r = run(["lark-cli", "docs", "+local-fetch", "--doc", TOKEN, "--scope", "table_geometry",
             "--detail", "full", "--block-id", bid])
    d = json.loads(r.stdout)
    if not d.get("ok"):
        print(label, "FETCH FAIL", json.dumps(d.get("error"), ensure_ascii=False)[:200])
        continue
    occ = d["data"]["command_result"]["occurrences"][0]
    rev = d["data"]["document"]["revision_id"]
    ucb = occ["update_context_base"]["table_option"]
    opt = {
        "instance": ucb["instance"],
        "expected_topology_fingerprint": ucb["expected_topology_fingerprint"],
        "expected_geometry_fingerprint": ucb["expected_geometry_fingerprint"],
        "action": "resize",
        "width_twips": TARGET_W,
        "height_twips": int(round(sum(occ["row_heights"]) * 15)),
    }
    pf = WORK / f"opt2_{bid}.json"
    pf.write_text(json.dumps(opt, ensure_ascii=False), encoding="utf-8")
    r = run(["lark-cli", "docs", "+local-update", "--doc", TOKEN, "--revision-id", str(rev),
             "--command", "table_geometry", "--block-id", bid, "--table-option", f"@{pf.name}"])
    d2 = json.loads(r.stdout)
    if d2.get("ok"):
        print(label, "OK rev", d2["data"]["command_result"]["new_revision_id"],
              "old cols", [round(x, 1) for x in occ["column_widths"]])
    else:
        print(label, "FAIL", json.dumps(d2.get("error"), ensure_ascii=False)[:300])
