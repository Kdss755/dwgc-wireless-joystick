#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""固件源码“累积版本注释”生成与维护脚本。

规则：
  1. 每个版本的改动说明统一维护在 `_audit/version_notes.json`（只放已有出处的注释内容）。
  2. 某个版本的源码头部必须包含“该版本自身 + 所有更早版本”的注释块；
     合并时按版本号排序（与既有源码一致：新版本在前、旧版本在后），不重复、不遗漏。
  3. 只替换源码头部 `// vX.Y.Z ...` 起始到 `// 编译口径` 之前的版本注释区，
     不改头部文件说明、主控信息、编译口径、串口指令和任何代码。
  4. 新增版本时：先往 `version_notes.json` 加该版本块，再运行：
       python _audit/version_comments.py
     或单独更新一个文件：
       python _audit/version_comments.py --file <xxx.ino> --version v0.9.56
     用 `--check` 只校验不改写。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = Path(r"D:\DWGC")
NOTES_PATH = REPO / "_audit" / "version_notes.json"
VER_RE = re.compile(r"^v\d+(?:\.\d+)+$")
HEADING_RE = re.compile(r"^// (v\d+(?:\.\d+)+)\s")
VERSION_LITERAL_RE = re.compile(r"v\d+(?:\.\d+)+")


def ver_key(v: str) -> tuple[int, ...]:
    if not VER_RE.match(v):
        raise ValueError(f"非法版本号: {v}")
    return tuple(int(x) for x in v[1:].split("."))


def find_future_versions(lines: list[str], target: str) -> list[str]:
    """返回注释中出现的、高于 target 的版本号（用于防止低版本源码误带高版本注释）。"""
    tkey = ver_key(target)
    higher: set[str] = set()
    for line in lines:
        for m in VERSION_LITERAL_RE.findall(line):
            if ver_key(m) > tkey:
                higher.add(m)
    return sorted(higher, key=ver_key)


def load_notes(path: Path = NOTES_PATH) -> dict[str, str]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    notes: dict[str, str] = {}
    for v, block in raw.items():
        if not VER_RE.match(v):
            raise ValueError(f"version_notes.json 含非法版本键: {v}")
        lines = block.splitlines()
        if not lines:
            raise ValueError(f"{v} 注释块为空")
        for ln in lines:
            if not ln.startswith("//"):
                raise ValueError(f"{v} 注释块存在非注释行: {ln!r}")
        m = HEADING_RE.match(lines[0])
        if not m or m.group(1) != v:
            raise ValueError(f"{v} 注释块首行版本不匹配: {lines[0]!r}")
        if sum(1 for ln in lines if HEADING_RE.match(ln)) != 1:
            raise ValueError(f"{v} 注释块含多个版本标题行")
        notes[v] = "\n".join(lines)
    return notes


def cumulative_lines(target: str, notes: dict[str, str]) -> list[str]:
    if target not in notes:
        raise KeyError(f"version_notes.json 缺少目标版本 {target} 的注释块")
    selected = [v for v in notes if ver_key(v) <= ver_key(target)]
    # 与现有源码头部保持一致：新版 -> 旧版；每个版本恰好出现一次。
    selected.sort(key=ver_key, reverse=True)
    if target not in selected:
        raise RuntimeError("目标版本未进入合并结果")
    out: list[str] = []
    for i, v in enumerate(selected):
        if i:
            out.append("//")
        out.extend(notes[v].splitlines())
    future = find_future_versions(out, target)
    if future:
        raise RuntimeError(
            f"{target} 的累积注释包含高于自身的版本号: {', '.join(future)}；"
            "请检查 version_notes.json 中对应注释块是否写入了未来版本"
        )
    return out


def rewrite_text(text: str, target: str, notes: dict[str, str]) -> str:
    eol = "\r\n" if "\r\n" in text else "\n"
    trailing_nl = text.endswith(("\n", "\r"))
    lines = text.splitlines()
    if not any(l.startswith("// 无线体感游戏摇杆系统") for l in lines[:8]):
        raise RuntimeError("找不到文件头标题行，拒绝改写")
    title_m = re.search(r"固件\s+(v\d+(?:\.\d+)+)", "\n".join(lines[:8]))
    if not title_m or title_m.group(1) != target:
        found = title_m.group(1) if title_m else "未识别"
        raise RuntimeError(
            f"文件头版本（{found}）与目标版本（{target}）不一致，拒绝写入"
        )
    try:
        end_idx = next(i for i, l in enumerate(lines) if l.startswith("// 编译口径"))
    except StopIteration as e:
        raise RuntimeError("找不到 `// 编译口径` 头部结束边界") from e
    heading_idxs = [
        i for i, l in enumerate(lines[:end_idx]) if HEADING_RE.match(l)
    ]
    if not heading_idxs:
        raise RuntimeError("找不到版本注释起始行")
    start_idx = heading_idxs[0]
    new_changelog = cumulative_lines(target, notes)
    # 起始行前保留文件说明/主控信息；版本注释区后接一个空注释行，再接原 `// 编译口径` 及其后内容。
    prefix = lines[:start_idx]
    tail = lines[end_idx:]
    new_lines = prefix + new_changelog + ["//"] + tail
    future = find_future_versions(prefix + new_changelog, target)
    if future:
        raise RuntimeError(
            f"文件头在 {target} 源码中出现了更高版本号: {', '.join(future)}"
        )
    out = eol.join(new_lines)
    if trailing_nl:
        out += eol
    return out


def parse_targets(notes: dict[str, str]) -> list[tuple[Path, str]]:
    targets: list[tuple[Path, str]] = [
        (REPO / "firmware" / "DWGC_Joystick" / "DWGC_Joystick.ino", "v0.9.57"),
        (
            REPO / "firmware" / "DWGC_Joystick_legacy" / "DWGC_Joystick_legacy.ino",
            "v0.9.27",
        ),
    ]
    rel = REPO / "firmware" / "releases"
    if rel.is_dir():
        for d in sorted(rel.iterdir()):
            if not d.is_dir() or not VER_RE.match(d.name):
                continue
            p = d / "source" / "DWGC_Joystick" / "DWGC_Joystick.ino"
            if p.is_file() and d.name in notes:
                targets.append((p, d.name))
    # 保留的旧版本备份源码也同步（只改注释区）。
    for p, ver in [
        (REPO / "_audit" / "backup_before_v0949" / "DWGC_Joystick.ino", "v0.9.48"),
        (
            REPO / "_audit" / "backup_before_v0950_app" / "DWGC_Joystick.ino",
            "v0.9.49",
        ),
    ]:
        if p.is_file() and ver in notes:
            targets.append((p, ver))
    return targets


def check_file(path: Path, target: str, notes: dict[str, str]) -> tuple[bool, str]:
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        return False, f"{path}: 非 UTF-8 ({e})"
    try:
        new = rewrite_text(text, target, notes)
    except Exception as e:  # noqa: BLE001
        return False, f"{path}: {e}"
    return (new == text), ("OK" if new == text else "需要更新")


def update_file(path: Path, target: str, notes: dict[str, str]) -> bool:
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    new = rewrite_text(text, target, notes)
    if new == text:
        return False
    data = new.encode("utf-8")
    if bom:
        data = b"\xef\xbb\xbf" + data
    path.write_bytes(data)
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="生成/校验累积版本注释")
    ap.add_argument("--file", help="只处理指定 .ino 文件")
    ap.add_argument("--version", help="与 --file 配合的目标版本，如 v0.9.55")
    ap.add_argument("--check", action="store_true", help="只校验，不写文件")
    ap.add_argument("--show", help="打印指定版本的累积注释块")
    args = ap.parse_args()

    notes = load_notes()
    if args.show:
        print("\n".join(cumulative_lines(args.show, notes)))
        return 0

    if args.file:
        if not args.version:
            ap.error("--file 需要同时提供 --version")
        targets = [(Path(args.file), args.version)]
    else:
        targets = parse_targets(notes)

    changed = 0
    failed = 0
    for path, ver in targets:
        if not path.is_file():
            print(f"SKIP {ver} {path} (不存在)")
            continue
        if args.check:
            ok, msg = check_file(path, ver, notes)
            print(("OK   " if ok else "FAIL ") + f"{ver} {path} :: {msg}")
            if not ok:
                failed += 1
        else:
            did = update_file(path, ver, notes)
            print(("UPDATED " if did else "OK      ") + f"{ver} {path}")
            changed += int(did)
    if args.check:
        print(f"\n校验完成：{len(targets) - failed}/{len(targets)} 通过")
        return 1 if failed else 0
    print(f"\n完成：{len(targets)} 个文件，{changed} 个有更新")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())