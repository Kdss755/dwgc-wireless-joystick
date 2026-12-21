# -*- coding: utf-8 -*-
"""Reorganize firmware build artifacts so every version-named folder matches its bin.

- Creates firmware/releases/vX.Y.Z/ with canonical bin(s) + SHA256SUMS.txt
- Moves old build cache dirs to D:\\DWGC_backups\\firmware_reorg_20261221\\old_build_dirs
- Renames current caches _build_v0954[_onenet] -> _build_v0955[_onenet] after moving old snapshots out
- Leaves source directories untouched
"""
import hashlib
import os
import re
import shutil
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
REPO = r'D:\DWGC'
FW = os.path.join(REPO, 'firmware')
REL = os.path.join(FW, 'releases')
BK = r'D:\DWGC_backups\firmware_reorg_20261221'

# canonical mapping: release version -> [(source relative to REPO, target filename)]
MAPPING = [
    ('v0.9.25', [('firmware/_build_v11/DWGC_Joystick.ino.bin', 'DWGC_Joystick_v0925.bin')]),
    ('v0.9.26', [('firmware/_build_v12/DWGC_Joystick.ino.bin', 'DWGC_Joystick_v0926.bin')]),
    ('v0.9.27', [('firmware/_build_v13c/DWGC_Joystick.ino.bin', 'DWGC_Joystick_v0927.bin'),
                 ('firmware/_build_legacy/DWGC_Joystick_legacy.ino.bin', 'DWGC_Joystick_legacy_v0927.bin')]),
    ('v0.9.30', [('firmware/_build_v0930_tinyusb/DWGC_Joystick.ino.bin', 'DWGC_Joystick_v0930.bin')]),
    ('v0.9.31', [('firmware/_build_v0931_tinyusb/DWGC_Joystick.ino.bin', 'DWGC_Joystick_v0931.bin')]),
    ('v0.9.35', [('firmware/_build_v0935/DWGC_Joystick.ino.bin', 'DWGC_Joystick_v0935.bin')]),
    ('v0.9.38', [('firmware/_build_v0938/DWGC_Joystick_v0938.bin', 'DWGC_Joystick_v0938.bin')]),
    ('v0.9.39', [('firmware/_build_v0939/DWGC_Joystick_v0939.bin', 'DWGC_Joystick_v0939.bin')]),
    ('v0.9.40', [('firmware/_build_v0940/DWGC_Joystick_v0940.bin', 'DWGC_Joystick_v0940.bin')]),
    ('v0.9.41', [('firmware/_build_v0941/DWGC_Joystick_v0941.bin', 'DWGC_Joystick_v0941.bin')]),
    ('v0.9.42', [('firmware/_build_v0942/DWGC_Joystick_v0942.bin', 'DWGC_Joystick_v0942.bin')]),
    ('v0.9.43', [('firmware/_build_v0943/DWGC_Joystick_v0943.bin', 'DWGC_Joystick_v0943.bin')]),
    ('v0.9.44', [('firmware/_build_v0943/DWGC_Joystick_v0944.bin', 'DWGC_Joystick_v0944.bin')]),
    ('v0.9.45', [('firmware/_build_v0943/DWGC_Joystick_v0945.bin', 'DWGC_Joystick_v0945.bin')]),
    ('v0.9.46', [('firmware/_build_v0946/DWGC_Joystick_v0946.bin', 'DWGC_Joystick_v0946.bin')]),
    ('v0.9.47', [('firmware/_build_v0946/DWGC_Joystick_v0947.bin', 'DWGC_Joystick_v0947.bin')]),
    ('v0.9.48', [('firmware/_build_v0946/DWGC_Joystick_v0948.bin', 'DWGC_Joystick_v0948.bin')]),
    ('v0.9.49', [('firmware/_build_v0946/DWGC_Joystick_v0949.bin', 'DWGC_Joystick_v0949.bin'),
                 ('firmware/_build_v0946/DWGC_Joystick_v0949_onenet.bin', 'DWGC_Joystick_v0949_onenet.bin')]),
    ('v0.9.50', [('firmware/_build_v0946/DWGC_Joystick_v0950.bin', 'DWGC_Joystick_v0950.bin')]),
    ('v0.9.51', [('firmware/_build_v0946/DWGC_Joystick_v0951.bin', 'DWGC_Joystick_v0951.bin')]),
    ('v0.9.52', [('firmware/_build_v0946/DWGC_Joystick_v0952.bin', 'DWGC_Joystick_v0952.bin')]),
    ('v0.9.53', [('firmware/_build_v0946/DWGC_Joystick_v0953.bin', 'DWGC_Joystick_v0953.bin')]),
    ('v0.9.54', [('_t/DWGC_v0954.bin', 'DWGC_Joystick_v0954.bin'),
                 ('_t/DWGC_v0954_onenet.bin', 'DWGC_Joystick_v0954_onenet.bin')]),
    ('v0.9.55', [('_t/DWGC_v0955.bin', 'DWGC_Joystick_v0955.bin'),
                 ('_t/DWGC_v0955_onenet.bin', 'DWGC_Joystick_v0955_onenet.bin')]),
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


os.makedirs(BK, exist_ok=True)
if os.path.exists(REL):
    # Only the folder just created by this script should be reused; fail if it already has unexpected content.
    existing = [x for x in os.listdir(REL) if x != 'README.md']
    if existing:
        raise RuntimeError('releases already exists with content: %r' % existing[:5])
else:
    os.makedirs(REL)

rows = []
for ver, items in MAPPING:
    vdir = os.path.join(REL, ver)
    os.makedirs(vdir, exist_ok=True)
    sums = []
    for src_rel, dst_name in items:
        src = os.path.join(REPO, src_rel.replace('/', os.sep))
        if not os.path.isfile(src):
            raise RuntimeError('missing source: ' + src)
        with open(src, 'rb') as f:
            data = f.read()
        if ver.encode('ascii') not in data:
            raise RuntimeError('embedded version %s not found in %s' % (ver, src_rel))
        dst = os.path.join(vdir, dst_name)
        shutil.copy2(src, dst)
        h = sha256(dst)
        if sha256(src) != h:
            raise RuntimeError('copy hash mismatch: ' + dst_name)
        sums.append('%s  %s\n' % (h, dst_name))
        rows.append((ver, dst_name, os.path.getsize(dst), time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(src))),
                     src_rel.replace('/', '\\'), h[:16]))
        print('copied %-7s %-36s <- %s  sha=%s' % (ver, dst_name, src_rel, h[:12]))
    with open(os.path.join(vdir, 'SHA256SUMS.txt'), 'w', encoding='ascii', newline='\n') as f:
        f.writelines(sums)

index_lines = [
    '# 固件版本归档目录',
    '',
    '> 规则：**一个文件夹只对应一个版本**，文件夹名就是固件内部 `FW_VERSION` 的版本号。',
    '> 每个版本目录内是 `DWGC_Joystick_vXXXX.bin`（纯 AP，`ONENET_ENABLE=0`）及需要时的 `_onenet.bin`（联网版，`ONENET_ENABLE=1`）。',
    '> 校验值见各版本文件夹里的 `SHA256SUMS.txt`。',
    '',
    '| 版本文件夹 | 固件文件 | 大小 (B) | 编译时间 | 原路径 | SHA256 前16位 |',
    '|---|---|---:|---|---|---|',
]
for ver, name, size, mtime, src, h16 in rows:
    index_lines.append('| `%s` | `%s` | %d | %s | `%s` | `%s` |' % (ver, name, size, mtime, src, h16))
index_lines += [
    '',
    '## 当前构建缓存',
    '',
    '- `firmware/_build_v0955/`：当前 v0.9.55 纯 AP 的 `arduino-cli` 增量构建缓存。',
    '- `firmware/_build_v0955_onenet/`：当前 v0.9.55 联网版（`-DONENET_ENABLE=1`）的增量构建缓存。',
    '- 下次升版本号时，先把对应缓存目录连同归档一起改名/归档，保证目录名继续与当前源码版本一致。',
    '',
    '## 旧目录',
    '',
    '原先混装多个版本的 `_build_vXXXX` 目录已完整移到 `D:\\DWGC_backups\\firmware_reorg_20261221\\old_build_dirs\\`，',
    '其中 v0.9.54/v0.9.55 快照 bin 也已分别归入本目录的 `v0.9.54` / `v0.9.55` 文件夹。',
    '',
]
with open(os.path.join(REL, 'README.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(index_lines))

# Move old v0.9.54 snapshot bins out of current build dirs (already archived above)
snap_dir = os.path.join(BK, 'old_snapshots')
os.makedirs(snap_dir, exist_ok=True)
for rel_src in ('firmware/_build_v0954/DWGC_Joystick_v0954.bin',
                'firmware/_build_v0954_onenet/DWGC_Joystick_v0954_onenet.bin'):
    src = os.path.join(REPO, rel_src.replace('/', os.sep))
    if os.path.isfile(src):
        dst = os.path.join(snap_dir, os.path.basename(src))
        shutil.move(src, dst)
        print('moved old snapshot to backup:', rel_src)

# Rename the two current build dirs to the version they actually contain (v0.9.55)
for old, new in (('_build_v0954', '_build_v0955'), ('_build_v0954_onenet', '_build_v0955_onenet')):
    src = os.path.join(FW, old)
    dst = os.path.join(FW, new)
    if os.path.exists(src):
        if os.path.exists(dst):
            raise RuntimeError('target already exists: ' + dst)
        os.rename(src, dst)
        print('renamed build cache: %s -> %s' % (old, new))

# Move all remaining old _build* dirs to backup (keep the two current v0.9.55 caches)
old_root = os.path.join(BK, 'old_build_dirs')
os.makedirs(old_root, exist_ok=True)
keep = {'_build_v0955', '_build_v0955_onenet'}
for name in sorted(os.listdir(FW)):
    if not name.startswith('_build') or name in keep:
        continue
    src = os.path.join(FW, name)
    dst = os.path.join(old_root, name)
    if not os.path.isdir(src):
        continue
    if os.path.exists(dst):
        raise RuntimeError('backup target already exists: ' + dst)
    os.rename(src, dst)
    print('moved old build dir to backup:', name)

print('\nDONE. releases=%d version dirs, bins=%d' % (len(MAPPING), len(rows)))