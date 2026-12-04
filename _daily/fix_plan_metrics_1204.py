# -*- coding: utf-8 -*-
"""方案书表1 口径清理：把硬件上做不到的量化目标改成可实测的。

判定依据（任务书原文）：
- 任务书 1(3) 只要求「提供游戏控制器与调试数据流两种输出方式，可切换使用」，
  **没有**要求 HID 轴 16 bit。→ M26 的 16 bit 属自加指标，降为 8 bit + UDP 16 bit。
- 任务书 1(6) 只要求「显示电量、低电量提醒」。→ M27 的 4.6 V 需真 5 V 取样才能实现，
  现接 3V3 只能测供电中断；把两种口径都写清，不假装达标。
其余 M19/M21/M22/M24/M28 是任务书原文要求，**保留不动**。
"""
import io
import sys
import docx

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

DOC = r'd:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx'

# (行号, 列号) -> 新文本
REPL = {
    # M26 量化目标：删掉任务书没要求的 16 bit，改为双通道各自的分辨率
    (26, 3): '1 ms 轮询；HID 轴 8 bit（TinyUSB 内置描述符），UDP 数据流轴 16 bit。'
             '任务书仅要求「游戏控制器 + 调试数据流双模可切换」，未规定 HID 位宽',
    # M26 测试方法：补上 8 bit 的判定方式
    (26, 4): 'USB 抓包读报告间隔；HID 轴值范围核对 −127…+127，UDP 报文字段核对 ±2000',
    # M27 量化目标：现接法只能测供电中断，4.6 V 级预警需换分压
    (27, 3): '现接法：3V3 轨 <2.9 V 判供电异常（可测供电中断，不可测 4.6 V 级跌落）。'
             '若需 4.6 V ±0.1 V 提前 ≥10 min 告警，分压须改 100 kΩ/20 kΩ 直接接 5V 排针，'
             '待采购后启用',
    (27, 4): '稳压电源阶梯降压，同时读串口每秒统计行 bat=x.xxV / low=N 核对',
}


def set_cell(cell, text):
    p = cell.paragraphs[0]
    if not p.runs:
        p.add_run(text)
    else:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r._element.getparent().remove(r._element)
    for extra in cell.paragraphs[1:]:
        extra._element.getparent().remove(extra._element)


d = docx.Document(DOC)
t = d.tables[0]
for (ri, ci), text in REPL.items():
    cell = t.rows[ri].cells[ci]
    print('BEFORE [%d,%d]: %s' % (ri, ci, cell.text[:90]))
    set_cell(cell, text)
    print('AFTER  [%d,%d]: %s' % (ri, ci, cell.text[:90]))

d.save(DOC)
print('saved', DOC)
