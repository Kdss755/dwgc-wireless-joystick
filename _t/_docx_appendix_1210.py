# -*- coding: utf-8 -*-
"""正文项数口径 + 附录 A 证据索引补 5 行"""
import copy
from docx import Document
from docx.table import _Row

DOC = r"D:\DWGC\项目问题与解决记录.docx"


def cell_set_text(cell, text):
    paras = cell.paragraphs
    p = paras[0]
    for extra in paras[1:]:
        extra._element.getparent().remove(extra._element)
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r._element.getparent().remove(r._element)


doc = Document(DOC)

# 正文项数
for p in doc.paragraphs:
    t = p.text
    if t.strip().startswith("表 1 共 28 项"):
        new = ("表 1 共 34 项，按价值从高到低排列，同价值内按发生时间先后；"
               "2026-12-10 的 6 条（第 13—15、27、28、34 项）随 v0.9.9—v0.9.15 一并补入。"
               "证据列给的是可直接复核的文件或章节，答辩前应能逐条打开对应文件。")
        runs = p.runs
        runs[0].text = new
        for r in runs[1:]:
            r._element.getparent().remove(r._element)

# 证据索引补行
t2 = doc.tables[2]
NEW = [
    ("docs\\UDP首轮完整数据复核.md",
     "16.31% 那轮的三层复核：测法三问题、逐帧归因表、工具四个坑与检索来源，M12—M14 口径的更正依据"),
    ("_t\\udp_1m.csv、_t\\wlan_1m.log",
     "v0.9.8 的 1 m 完整证据：6,517 帧 / 69.79 s / 丢包 1.24%（同毫秒跳变 40 + 真断流 42），全程 ch1、RSSI −41 dBm"),
    ("tools\\udp_recv.py",
     "收端 v0.4：perf_counter 单调时钟与 t_mono_ms 列、SO_RCVBUF 2 MB、收发线程分离、丢包归因分类"),
    ("tools\\link_test.ps1、link_test_1m.bat、link_test_5m.bat",
     "串口 + UDP 双采集一键脚本，逐 10 s 落 RSSI；1 m 版已跑通，5 m 版待用（N13）"),
    ("_t\\cal_1210_capture.csv、_t\\cal_1210_result.log",
     "2026-12-10 第三轮标定原始数据（4,814 帧）与结果：中位 L 1575/1580、R 1600/1560、T 1596 mV"),
    ("_t\\项目问题与解决记录_备份_v12.docx",
     "改到 v1.3 之前的存档，用于比对 12-10 新增条目与原有格式"),
]
last_tr = t2.rows[-1]._tr
for a, b in NEW:
    tr = copy.deepcopy(last_tr)
    t2._tbl.append(tr)
    row = _Row(tr, t2)
    cell_set_text(row.cells[0], a)
    cell_set_text(row.cells[1], b)

doc.save(DOC)
print("证据索引行数", len(t2.rows))
for row in t2.rows[-7:]:
    print(" | ".join(c.text.strip()[:50] for c in row.cells))
