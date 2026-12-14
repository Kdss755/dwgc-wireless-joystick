#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ParamBlob 184-hex 解码器（M33 档案核对用）

用法：
    python blob_decode.py <184位hex>            # 直接传
    python blob_decode.py @file.txt             # 从文件里读（自动抓第一串 184 hex）
从 OneNET 控制台复制的 cfg_archive 值直接粘在命令行也行。

结构体定义见 firmware/DWGC_Joystick/DWGC_Joystick.ino 的 ParamBlob：
    uint32 magic; uint16 ver; uint16 crc; uint32 seq;
    float cx, cy, cx2, cy2, tc, tsp, tsn;
    float dz, tdead, knee, gain;
    float lo[4], hi[4];
    uint8 mode; uint8 pad[3];
    => 92 B = 184 hex，小端序，packed
"""
import re
import struct
import sys

MAGIC = 0x44574743  # 'DWGC'


def crc16_ccitt(data: bytes) -> int:
    c = 0xFFFF
    for byte in data:
        c ^= byte << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if (c & 0x8000) else (c << 1) & 0xFFFF
    return c


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    arg = sys.argv[1]
    if arg.startswith("@"):
        with open(arg[1:], "r", encoding="utf-8", errors="ignore") as f:
            blob = f.read()
    else:
        blob = arg
    m = re.search(r"[0-9a-fA-F]{184}", blob.replace(" ", "").replace("\n", ""))
    if not m:
        print("没找到 184 位 hex（当前字符数 %d）" % len(blob.strip()))
        return 1
    hexs = m.group(0).lower()
    raw = bytes.fromhex(hexs)
    if len(raw) != 92:
        print("长度 %d B，不等于 92" % len(raw))
        return 1

    magic, ver, crc, seq = struct.unpack_from("<IHHI", raw, 0)
    f = struct.unpack_from("<19f", raw, 12)
    cx, cy, cx2, cy2, tc, tsp, tsn = f[0:7]
    dz, tdead, knee, gain = f[7:11]
    lo = f[11:15]
    hi = f[15:19]
    mode = raw[88]

    calc = crc16_ccitt(raw[8:])
    print("magic  = 0x%08X %s" % (magic, "'DWGC' ✓" if magic == MAGIC else "'DWGC' ✗"))
    print("ver    = %d" % ver)
    print("crc    = 0x%04X   (实算 0x%04X)  %s"
          % (crc, calc, "✓ 一致" if crc == calc else "✗ 不一致 —— 这份档案会被固件拒收"))
    print("seq    = %d" % seq)
    print("center : Lx=%.1f Ly=%.1f Rx=%.1f Ry=%.1f T=%.1f mV" % (cx, cy, cx2, cy2, tc))
    print("扳机   : span+=%.1f span-=%.1f mV" % (tsp, tsn))
    print("死区   : joy=%.1f mV  trig=%.1f mV" % (dz, tdead))
    print("曲线   : knee=%.3f  low_gain=%.3f" % (knee, gain))
    print("极值 lo: " + ", ".join("%.0f" % v for v in lo) + " mV")
    print("极值 hi: " + ", ".join("%.0f" % v for v in hi) + " mV")
    print("mode   = %d" % mode)
    return 0 if crc == calc else 3


if __name__ == "__main__":
    sys.exit(main())