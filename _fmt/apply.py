# -*- coding: utf-8 -*-
"""按顺序执行 block_replace：先 5 张表列宽，再 15 条参考文献悬挂缩进。"""
import shutil
import subprocess
from pathlib import Path

TOKEN = "zJz8OUVp9Fc5TFLT3XL0j9IFXEW"
WORK = Path(r"D:\DWGC\_fmt")

pairs = [
    ("dox6YJ7rAz22MAn5FGEuO0zoS2B", "tbl_方案类型.xml", "t1.xml", "表1.1"),
    ("doxl6g1Y6hUo7jxhiREO57kLjcC", "tbl_信号.xml", "t2.xml", "表2.1"),
    ("dox0gPAiIADej7OC9ZwRH043x3h", "tbl_字段.xml", "t3.xml", "表2.2"),
    ("doxaNfcZpUPcDddtZjQIC8FPws6", "tbl_任务书条款.xml", "t4.xml", "表2.3"),
    ("doxU545PCtUrY1bAYZhcWDoTS0O", "tbl_类别.xml", "t5.xml", "表3.1"),
]
for i in range(1, 16):
    pairs.append((None, f"ref_{i:02d}.xml", f"r{i:02d}.xml", f"参考[{i}]"))

# 统一改成 ASCII 文件名，避免 @ 路径里的中文
for _, src, dst, _ in pairs:
    shutil.copyfile(WORK / src, WORK / dst)

ref_ids = [
    "doxCRf7uxJpk7LjteRkQvcIHsVO", "doxc68KyZSQU1YiIqubelaLvwO7", "doxZzYVg2BfzFrX9Y88QiIZyeao",
    "doxMdRuzfz3lH5UQXM1XaBTYe75", "doxKiZbAxI96Safmh30vVPPVreR", "dox55yB4tsSvydmg9nBW8cvkpA4",
    "doxJRjnuQ6FjbZuNU1ePkPas8K3", "doxSeOHCCUtQEgM09RxmkrrEsvJ", "dox1CBZbHDKK6tuS2FjDwG7mJGA",
    "doxsuck0Zrx6ObTJy43zA0UkXb6", "doxNRMRFv47j9O3BEIiobtmbRv9", "doxfEZIdj4wpPWoN4VIO9kUrc3z",
    "doxQ6KSxlo0sG3yuIgZOE3vKle0", "dox0QWNAb1HEKnwS2QZnAc0YxZQ", "doxgckMTxXqshXB65WNp4NL64UP",
]
pairs = pairs[:5] + [(ref_ids[i], pairs[5 + i][1], pairs[5 + i][2], pairs[5 + i][3]) for i in range(15)]

for block_id, _, dst, label in pairs:
    cmd = ["lark-cli", "docs", "+local-update", "--doc", TOKEN,
           "--command", "block_replace", "--block-id", block_id, "--content", f"@{dst}"]
    r = subprocess.run(cmd, capture_output=True, encoding="utf-8", cwd=str(WORK), timeout=180)
    ok = '"ok"' in (r.stdout or "")
    print(f"{label:8s} rc={r.returncode} ok={ok} {(r.stdout or '').strip()[:160]} {(r.stderr or '').strip()[:160]}")
