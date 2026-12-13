# -*- coding: utf-8 -*-
"""表1.1 由 5 列并为 4 列：输出方式并入典型实现，列宽重分配，文字重写。"""
import docx
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

F = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d = docx.Document(F)

T = [x for x in d.element.body.iter(qn('w:tbl'))
     if '方案类型' in ''.join(y.text or '' for y in x.iter(qn('w:t')))[:50]][0]

W4 = [1330, 2355, 1560, 1435]          # twips，合计 6680

def set_cell_text(tc, text):
    ps = tc.findall(qn('w:p'))
    for extra in ps[1:]:
        tc.remove(extra)
    p = Paragraph(ps[0], d)
    if not p.runs:
        p.add_run('')
    p.runs[0].text = text
    for r in p.runs[1:]:
        r.text = ''

def set_tcw(tc, w):
    tcPr = tc.find(qn('w:tcPr'))
    if tcPr is None:
        tcPr = tc.makeelement(qn('w:tcPr'), {})
        tc.insert(0, tcPr)
    tcW = tcPr.find(qn('w:tcW'))
    if tcW is None:
        tcW = tcPr.makeelement(qn('w:tcW'), {})
        tcPr.insert(0, tcW)
    tcW.set(qn('w:w'), str(w))
    tcW.set(qn('w:type'), 'dxa')
    return tcPr

rows = T.findall(qn('w:tr'))
# 1) 合并第 2、3 列
for tr in rows:
    tcs = tr.findall(qn('w:tc'))
    if len(tcs) < 5:
        continue
    a, b = tcs[1], tcs[2]
    ta = ''.join(x.text or '' for x in a.iter(qn('w:t'))).strip()
    tb = ''.join(x.text or '' for x in b.iter(qn('w:t'))).strip()
    set_cell_text(a, (ta + '；' + tb) if tb else ta)
    tcPr = set_tcw(a, W4[1])
    gs = tcPr.find(qn('w:gridSpan'))
    if gs is None:
        gs = tcPr.makeelement(qn('w:gridSpan'), {})
        tcPr.append(gs)
    gs.set(qn('w:val'), '2')
    tr.remove(b)

# 2) 网格改为 4 列
grid = T.find(qn('w:tblGrid'))
for g in list(grid.findall(qn('w:gridCol'))):
    grid.remove(g)
for w in W4:
    gc = grid.makeelement(qn('w:gridCol'), {qn('w:w'): str(w)})
    grid.append(gc)

# 3) 重写文字
final = [
    ['方案类型', '典型实现与输出', '校准与配置', '主要局限'],
    ['商用无线手柄', 'Xbox、PS、Switch 原厂；私有 2.4 GHz 或蓝牙 HID', '产线校准，用户不可调', '协议封闭，漂移后整机更换'],
    ['开源 DIY 手柄', 'nRF52 或 ESP32 自制；蓝牙 HID 或串口', '需重烧固件改参数', '延迟与抖动偏大，缺诊断'],
    ['无线采集系统', 'ESP32 + 传感器 + 上位机；UDP/TCP 自定义帧', '上位机可配置，终端少校准', '仅面向缓变量，缺死区映射'],
    ['本课题方案', 'ESP32-S3 + KY-023×3 + MPU6050；USB HID 与 UDP 双模', '一键校准、四套配置掉电保存、漂移检测', '单套样机，未验量产一致性'],
]
for tr, texts in zip(rows, final):
    tcs = tr.findall(qn('w:tc'))
    assert len(tcs) == 4, (len(tcs), texts[0])
    for tc, w, txt in zip(tcs, W4, texts):
        set_tcw(tc, w)
        set_cell_text(tc, txt)
print('表1.1 已改为 4 列 4 行')

d.save(F)
print('saved')
