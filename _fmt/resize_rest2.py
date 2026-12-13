# -*- coding: utf-8 -*-
"""剩余表：2.2 / 2.3 / 3.1。"""
import json
import subprocess
from pathlib import Path

TOKEN = "zJz8OUVp9Fc5TFLT3XL0j9IFXEW"
WORK = Path(r"D:\DWGC\_fmt")
TARGET_W = 7800

tables = [
    ("dox0gPAiIADej7OC9ZwRH043x3h", "表2.2"),
    ("doxaNfcZpUPcDddtZjQIC8FPws6", "表2.3"),
    ("doxU545PCtUrY1bAYZhcWDoTS0O", "表3.1"),
]


def run(cmd):
    return subprocess.run(cmd, capture_output=True, encoding="utf-8", cwd=str(WORK), timeout=180)


for bid, label in tables:
    r = run(["lark-cli", "docs", "+local-fetch", "--doc", TOKEN, "--scope", "table_geometry",
             "--detail", "full", "--block-id", bid])
    try:
        d = json.loads(r.stdout)
    except Exception:
        print(label, "FETCH RAW FAIL", (r.stdout or "")[:200], (r.stderr or "")[-300:])
        continue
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
    pf = WORK / f"opt3_{bid}.json"
    pf.write_text(json.dumps(opt, ensure_ascii=False), encoding="utf-8")
    r = run(["lark-cli", "docs", "+local-update", "--doc", TOKEN, "--revision-id", str(rev),
             "--command", "table_geometry", "--block-id", bid, "--table-option", f"@{pf.name}"])
    try:
        d2 = json.loads(r.stdout)
    except Exception:
        print(label, "UPDATE RAW FAIL", (r.stdout or "")[:200], (r.stderr or "")[-400:])
        continue
    if d2.get("ok"):
        print(label, "OK rev", d2["data"]["command_result"]["new_revision_id"],
              "old", [round(x, 1) for x in occ["column_widths"]])
    else:
        print(label, "FAIL", json.dumps(d2.get("error"), ensure_ascii=False)[:300])
