# -*- coding: utf-8 -*-
"""把 2026-12-04 的「5V 引脚带载塌陷」发现追加进 项目问题与解决记录.docx。

沿用 docx_append.style_like 克隆末行字体与段落格式，不新建样式。
"""
import sys

sys.path.insert(0, r'D:\DWGC\_daily')
from docx import Document
from docx_append import style_like

P = r'D:\DWGC\docs\项目问题与解决记录.docx'
d = Document(P)


def add(t, cells):
    src = t.rows[-1]
    new = t.add_row()
    for i, v in enumerate(cells):
        style_like(new.cells[i], src.cells[min(i, len(src.cells) - 1)], v)


# 表1 问题清单（22 项，三星：影响单个模块实现 + 一次完整调试）
add(d.tables[0], [
    '22\u3000\u2605\u2605\u2605',
    '电源检测分压接板载 5V 后中点恒为 0，一度误判为接线错误',
    '现象：同一套 1 kΩ×2 分压，上端接 5V 时串口 plain=0、span=0；'
    '拔掉地线后读到 3097 满量程且 span 高达 1800 以上，曾被当成“5V 经 R1 拉满”。'
    '根因：排针 5V 经两路 Type-C 的 VBUS 防反灌二极管汇流，'
    '空载万用表读约 4.7 V，接 2 kΩ 即塌陷，带不动分压负载；3097 实为浮空乱跳。',
    '上端改接 3V3，分压立即正常。接线表补「5V 引脚不能带载」结论、三条出路与排查口诀；'
    '把 VBAT_LOW_MV 4600→2900、还原系数 ×2→×1 列入待办 0；'
    'M27 低电量阈值的「5V 直供」表述需随之重述。',
    '收益：定位真因，停止按“接线错”反复改线，并从官方硬件设计指南找到依据。'
    '代价：多花约半天，且固件口径与 M27 判据尚未同步。',
    'docs/接线表.md「电源检测」；已有资源/ESP32-S3硬件设计指南-乐鑫官方.pdf；'
    'PowerCheck 串口记录',
])

# 表2 尚未关闭的问题
add(d.tables[1], [
    'N8',
    '电源检测固件口径与硬件不一致',
    '硬件已改接 3V3 且分压正常，但 config.h 的 VBAT_LOW_MV 仍为 4600、vbat 还原仍乘 2',
    '改 VBAT_LOW_MV=2900、还原系数 ×1，重编上板后 vbat 应稳定在 33 附近；'
    '同时重述 M27 的判据口径',
    'M27',
])

# 表3 证据索引
add(d.tables[2], [
    '已有资源/ESP32-S3硬件设计指南-乐鑫官方.pdf',
    '官方板级设计参考：电源与 VBUS 处理、参考原理图、上拉与布线要求（2026-12-04 下载，39 页）',
])

# 正文「表 1 共 21 项」→ 22 项
hit = False
for p in d.paragraphs:
    if '表 1 共 21 项' in p.text:
        for r in p.runs:
            if '21 项' in r.text:
                r.text = r.text.replace('21 项', '22 项')
                hit = True
        if not hit:
            p.runs[0].text = p.text.replace('21 项', '22 项')
            for r in p.runs[1:]:
                r.text = ''
            hit = True
        break

d.save(P)
print('[OK] 表1 22 行 / 表2 8 行 / 表3 12 行; 项数修改:', hit)
