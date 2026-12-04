# -*- coding: utf-8 -*-
"""2026-12-04 巡检补记：把 docs 副本里那条「5V 引脚带载塌陷」合并进根目录权威版。

根目录 D:\\DWGC\\项目问题与解决记录.docx（12-03 版，22 条，含第 17 条 ADC 串扰）
docs 副本（12-02 版 + 12-04 追加的 5V 带载，缺 ADC 串扰）

本脚本只改根目录那份：按 ★★★ 归位插入、重编号、补表2/表3。
"""
import copy
import re
import sys

sys.path.insert(0, r'D:\DWGC\_daily')
from docx import Document
from docx.table import _Row
from docx_append import style_like

P = r'D:\DWGC\项目问题与解决记录.docx'
d = Document(P)

# ---------- 表1：插入到第 16 行之后（★★★ 组末尾，ADC 串扰 17 之前） ----------
t = d.tables[0]
anchor = t.rows[16]
src = t.rows[16]
new_tr = copy.deepcopy(src._tr)
anchor._tr.addnext(new_tr)
new = _Row(new_tr, t)

cells = [
    '17\u3000\u2605\u2605\u2605',
    '电源检测分压接板载 5V 后中点恒为 0，一度误判为接线错误',
    '现象：同一套 1 kΩ×2 分压，上端接 5V 时串口 plain=0、span=0；'
    '拔掉地线后读到 3097 满量程且 span 高达 1800 以上，曾被当成"5V 经 R1 拉满"。'
    '根因：排针 5V 经两路 Type-C 的 VBUS 防反灌二极管汇流，空载万用表读约 4.7 V，'
    '接 2 kΩ 即塌陷，带不动分压负载；3097 实为浮空乱跳。',
    '上端改接 3V3，分压立即正常。接线表补「5V 引脚不能带载」结论与排查口诀；'
    'config.h 的 VBAT_LOW_MV 4600→2900、VBAT_SRC 口径随之重述，'
    'M27 低电量阈值的「5V 直供」表述同步改写。',
    '收益：定位真因，停止按"接线错"反复改线，并从官方硬件设计指南找到依据。'
    '代价：多花约半天；副作用是 3V3 轨经 LDO 恒定，测不出 4.6 V 级跌落，'
    '电量只能回答"供电在不在"，算不出百分比。',
    'docs/接线表.md「电源检测」；已有资源/ESP32-S3硬件设计指南-乐鑫官方.pdf；PowerCheck 串口记录',
]
for i, v in enumerate(cells):
    cell = new.cells[i]
    for p in cell.paragraphs[1:]:
        p._element.getparent().remove(p._element)
    style_like(cell, src.cells[i], v)

# ---------- 重编号 1..N ----------
def renumber(tbl):
    for idx, row in enumerate(tbl.rows[1:], start=1):
        cell = row.cells[0]
        done = False
        for p in cell.paragraphs:
            for r in p.runs:
                if re.match(r'^\s*\d+', r.text):
                    r.text = re.sub(r'^\s*\d+', str(idx), r.text, count=1)
                    done = True
                    break
            if done:
                break

renumber(t)

# ---------- 表2：补 N9 ----------
t2 = d.tables[1]
n9 = [
    'N9',
    'v0.9 新增功能尚未上板验证',
    'OLED(8/9)、NVS 24 项、深睡唤醒(EXT1+RTC)、ack 链路判定、双模切换均只编译通过，未上板',
    '逐项上板：I2C 扫到 0x3C；断电重启参数不丢；EXT1 按键能唤醒；拔上位机 300 ms 内判断线',
    'M15、M18、M21、M26、M28',
]
row = t2.add_row()
for i, v in enumerate(n9):
    style_like(row.cells[i], t2.rows[-2].cells[min(i, len(t2.rows[-2].cells) - 1)], v)

# ---------- 表3：补官方硬件设计指南 ----------
t3 = d.tables[2]
ev = [
    '已有资源/ESP32-S3硬件设计指南-乐鑫官方.pdf',
    '官方板级设计参考：电源与 VBUS 处理、参考原理图、上拉与布线要求（2026-12-04 下载，39 页）',
]
row3 = t3.add_row()
for i, v in enumerate(ev):
    style_like(row3.cells[i], t3.rows[-2].cells[min(i, len(t3.rows[-2].cells) - 1)], v)

# ---------- 正文项数 22 → 23 ----------
hit = False
for p in d.paragraphs:
    if '表 1 共' in p.text and ('22 项' in p.text or '21 项' in p.text):
        full = p.text.replace('21 项', '23 项').replace('22 项', '23 项')
        for r in p.runs[1:]:
            r.text = ''
        p.runs[0].text = full
        hit = True
        break

d.save(P)
print('[OK] 表1 %d 行 / 表2 %d 行 / 表3 %d 行；正文项数改写: %s'
      % (len(t.rows), len(t2.rows), len(t3.rows), hit))
