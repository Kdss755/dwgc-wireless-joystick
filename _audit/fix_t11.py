# -*- coding: utf-8 -*-
"""重排表1.1：列宽按内容重分配，去掉“加加加”式表述，缩短单元格文字。"""
import docx
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

F = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d = docx.Document(F)

T = [x for x in d.element.body.iter(qn('w:tbl'))
     if '方案类型' in ''.join(y.text or '' for y in x.iter(qn('w:t')))[:50]][0]

widths = [1150, 1900, 1250, 1400, 980]
grid = T.find(qn('w:tblGrid'))
for g, w in zip(grid.findall(qn('w:gridCol')), widths):
    g.set(qn('w:w'), str(w))

rows = T.findall(qn('w:tr'))
for tr in rows:
    for tc, w in zip(tr.findall(qn('w:tc')), widths):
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

def rep_in_cell(tc, old, new):
    p = Paragraph(tc.find(qn('w:p')), d)
    if old not in p.text:
        return False
    full = p.text
    pos = full.index(old)
    newfull = full[:pos] + new + full[pos + len(old):]
    p.runs[0].text = newfull
    for r in p.runs[1:]:
        r.text = ''
    return True

edits = [
    ('Xbox、PlayStation、Switch原厂手柄', 'Xbox、PS、Switch 原厂'),
    ('私有2.4 GHz或蓝牙HID', '私有 2.4 GHz 或蓝牙 HID'),
    ('产线校准，用户不可调', '产线校准，用户不可调'),
    ('协议封闭，漂移后只能整机更换', '协议封闭，漂移后整机更换'),
    ('基于nRF52或ESP32的自制手柄', 'nRF52 或 ESP32 自制'),
    ('蓝牙HID或串口', '蓝牙 HID 或串口'),
    ('需重新烧录固件修改参数', '需重烧固件改参数'),
    ('延迟与抖动偏大，缺少诊断手段', '延迟与抖动偏大，缺诊断'),
    ('无线数据采集系统', '无线采集系统'),
    ('ESP32加传感器加上位机', 'ESP32 + 传感器 + 上位机'),
    ('UDP或TCP自定义帧', 'UDP/TCP 自定义帧'),
    ('上位机可配置，终端少有校准', '上位机可配置，终端少校准'),
    ('仅面向缓变量，缺死区与映射', '仅面向缓变量，缺死区映射'),
    ('ESP32-S3加三只KY-023加MPU6050加Qt与Android', 'ESP32-S3 + KY-023×3 + MPU6050 + Qt/安卓'),
    ('USB HID与UDP双模', 'USB HID 与 UDP 双模'),
    ('一键校准、四套配置掉电保存、OneNET档案备份、漂移检测', '一键校准、四套配置掉电保存、漂移检测'),
    ('单套样机，未验证量产一致性', '单套样机，未验量产一致性'),
]
n = 0
for tr in rows:
    for tc in tr.findall(qn('w:tc')):
        for old, new in edits:
            if rep_in_cell(tc, old, new):
                n += 1
print('表1.1 替换', n, '处（应为 16）')

d.save(F)
print('saved')
