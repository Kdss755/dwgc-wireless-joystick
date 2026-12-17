# -*- coding: utf-8 -*-
"""v0.9.49 实测后同步量化书：M6 默认死区 5%、M8 组合滤波、表3预设行。"""
import docx, shutil, os

F = r'D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx'
BAK = r'D:\DWGC\_audit\量化书_before_v0949.docx'
if not os.path.exists(BAK):
    shutil.copy2(F, BAK)
d = docx.Document(F)

def set_para(p, text):
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r.text = ''
    else:
        p.add_run(text)

def set_cell(cell, text):
    ps = cell.paragraphs
    set_para(ps[0], text)
    for extra in ps[1:]:
        extra._element.getparent().remove(extra._element)

def row_by_code(tb, code):
    for row in tb.rows:
        if row.cells[0].text.strip().startswith(code):
            return row
    return None

set_para(d.paragraphs[3], '2026 年 11 月（2026-12-17 深夜按实机 v0.9.49 修订）')

t0 = None
for tb in d.tables:
    if tb.rows and '编号' in tb.rows[0].cells[0].text and '指标' in tb.rows[0].cells[1].text:
        t0 = tb
        break
assert t0 is not None

r = row_by_code(t0, 'M6')
set_cell(r.cells[3], '任务书 2%—10% 可调、默认 5%；固件可调 10—400 mV（覆盖 2%—10%）。v0.9.49 出厂四套：p1 竞速 60 mV、p2 精准 73 mV（默认档，73/1450≈5.03%）、p3 格斗 105 mV、p4 自定义 75 mV；串口 P 回读 60/73/105/75 mV，默认 5% 达标')

r = row_by_code(t0, 'M8')
set_cell(r.cells[3], '群延迟 ≤7 ms（量化目标）；任务书底线 ≤15 ms。v0.9.49 实机为 3 点滑动平均 + 一阶低通组合（τ=3.3 ms、α≈0.780、Ts=5 ms）：理论 Gd=5.0+1.41=6.41 ms；12-17 阶跃实测首拍 26.00%、第二拍 57.70%、第三拍 90.70%，到 90% 9.91 ms，面积法实测群延迟上升 6.39 ms / 下降 6.34 ms，均 ≤7 ms')

for tb in d.tables:
    for row in tb.rows:
        if any('默认 5% 半径' in c.text for c in row.cells):
            set_cell(row.cells[2], '中位 ±205 码为按默认 5% 的换算值；v0.9.49 实机四套预设 60/73/105/75 mV（按 1450 mV 半程约 4.1%/5.0%/7.2%/5.2%），默认档案 2=73 mV≈5.03%、约 ±121 码；可调 10—400 mV 覆盖 2%—10%')

d.save(F)
print('saved', F)
d2 = docx.Document(F)
t0 = [tb for tb in d2.tables if tb.rows and '编号' in tb.rows[0].cells[0].text and '指标' in tb.rows[0].cells[1].text][0]
for code in ['M6', 'M8']:
    r = row_by_code(t0, code)
    print(code, '=>', ' | '.join(' '.join(c.text.split()) for c in r.cells)[:320])
for tb in d2.tables:
    for row in tb.rows:
        if row.cells[0].text.strip().startswith('默认 5% 半径'):
            print('CHECK:', ' | '.join(' '.join(c.text.split()) for c in row.cells)[:300])