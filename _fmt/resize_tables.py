# -*- coding: utf-8 -*-
"""把 5 张嵌套表整表宽度拉到约 520px（7800 twips），高度保持当前值。"""
import json
import subprocess
from pathlib import Path

TOKEN = "zJz8OUVp9Fc5TFLT3XL0j9IFXEW"
WORK = Path(r"D:\DWGC\_fmt")
TARGET_W = 7800  # 520px * 15

tables = [
    ("dox6YJ7rAz22MAn5FGEuO0zoS2B", "表1.1"),
    ("doxl6g1Y6hUo7jxhiREO57kLjcC", "表2.1"),
    ("dox0gPAiIADej7OC9ZwRH043x3h", "表2.2"),
    ("doxaNfcZpUPcDddtZjQIC8FPws6", "表2.3"),
    ("doxU545PCtUrY1bAYZhcWDoTS0O", "表3.1"),
]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, encoding="utf-8", cwd=str(WORK), timeout=180)
    return r


for bid, label in tables:
    r = run(["lark-cli", "docs", "+local-fetch", "--doc", TOKEN, "--scope", "table_geometry",
             "--detail", "full", "--block-id", bid])
    try:
        d = json.loads(r.stdout)
    except Exception:
        print(label, "FETCH PARSE FAIL", (r.stderr or "")[-300:])
        continue
    if not d.get("ok"):
        print(label, "FETCH FAIL", json.dumps(d.get("error"), ensure_ascii=False)[:200])
        continue
    res = d["data"]["command_result"]
    occ = res["occurrences"][0]
    rev = d["data"]["document"]["revision_id"]
    ucb = occ["update_context_base"]
    h_px = sum(occ["row_heights"])
    params = {
        "table_option": {
            "expected_geometry_fingerprint": ucb["table_option"]["expected_geometry_fingerprint"],
            "expected_topology_fingerprint": ucb["table_option"]["expected_topology_fingerprint"],
            "instance": ucb["table_option"]["instance"],
            "action": "resize",
            "width_twips": TARGET_W,
            "height_twips": int(round(h_px * 15)),
        }
    }
    pf = WORK / f"opt_{bid}.json"
    pf.write_text(json.dumps(params, ensure_ascii=False), encoding="utf-8")
    r = run(["lark-cli", "docs", "+local-update", "--doc", TOKEN, "--revision-id", str(rev),
             "--command", "table_geometry", "--block-id", bid, "--table-option", f"@{pf.name}"])
    try:
        d2 = json.loads(r.stdout)
    except Exception:
        print(label, "UPDATE PARSE FAIL", (r.stderr or "")[-400:])
        continue
    if d2.get("ok"):
        cols = d2["data"]["command_result"].get("column_widths") or d2["data"]["command_result"]
        print(label, "OK rev", d2["data"]["command_result"].get("new_revision_id"), cols)
    else:
        print(label, "FAIL", json.dumps(d2.get("error"), ensure_ascii=False)[:300])
