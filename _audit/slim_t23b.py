# -*- coding: utf-8 -*-
"""表2.3 压成 7 行（6 组 + 体感一行）。"""
import copy
import docx
from docx.table import Table
from docx.oxml.ns import qn

F = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d = docx.Document(F)

def get_table():
    T = [Table(el, d) for el in d.element.body.findall('.//' + qn('w:tbl'))]
    return next(x for x in T if x.rows[0].cells[0].text.strip() == '任务书条款')

def set_cell(cell, text):
    p = cell.paragraphs[0]
    for extra in cell.paragraphs[1:]:
        extra._element.getparent().remove(extra._element)
    runs = p.runs
    if runs:
        runs[0].text = text
        for r in runs[1:]:
            r._element.getparent().remove(r._element)
    else:
        p.add_run(text)

rows = [
 ('采样与输出\n3(1)', '采样周期≤10 ms（≥100 Hz）；UDP上报≥50帧/s；HID报告1 ms、免驱识别',
  '逻辑分析仪测采样标志翻转或以固件打点替代；上位机统计10 s收帧数；USB抓包核对报告间隔'),
 ('采集与映射\n3(2)', '有效量化≥10 bit；未校准中位偏差≤5%、校准后≤1%；端点误差≤2%、中点≤1.5%',
  '静置与满偏各采1000点统计码值跨度；五点校准后与量程尺逐点比对'),
 ('滤波与死区\n3(3)', '滑动平均加一阶低通，群延迟≤15 ms；死区2%—10%可调、默认5%',
  '阶跃输入测输出达50%的时刻；逐档测刚好触发输出的偏移量'),
 ('延迟与链路\n3(4)(5)', 'P50≤20 ms、P95≤30 ms、单帧≤50 ms；连续5 min丢包≤1%；断线判定≤500 ms、重连≤3 s、1帧内回中',
  '双端时间戳统计1000帧；Wireshark按序号缺口统计；断网10次记恢复时间'),
 ('校准、配置与电源\n3(6)(7)(8)', '一键校准≤60 s；≥3套配置掉电不丢、上电自动加载；功耗≤2 W、续航≥6 h、低电压提示',
  '秒表计时；反复上下电20次逐项核对；USB电压电流表满电运行至关机'),
 ('上位机与手机端\n3(9)', '上位机刷新≥30帧/s，显示四轴、按键、采样周期、链路质量与电量；手机端连接≤10 s',
  '帧计数打点；秒表与日志时间戳'),
]

# 先改写现有前 6 行
t = get_table()
for i, (a, b, c) in enumerate(rows, start=1):
    cells = t.rows[i].cells
    set_cell(cells[0], a)
    set_cell(cells[1], b)
    set_cell(cells[2], c)

# 追加体感行
t = get_table()
last_tr = t.rows[-1]._tr
last_tr.addnext(copy.deepcopy(last_tr))
t = get_table()
cells = t.rows[-1].cells
set_cell(cells[0], '体感通道\n本课题增设')
set_cell(cells[1], '静态倾角漂移≤1°，体感通道延迟≤50 ms，倾斜范围±30°、死区6°')
set_cell(cells[2], '水平台与量角器逐点比对；双端时间戳统计体感帧')

# 从尾部删到只剩 8 行
while True:
    t = get_table()
    if len(t.rows) <= 8:
        break
    tr = t.rows[-1]._tr
    tr.getparent().remove(tr)

t = get_table()
print('最终行数', len(t.rows))
for i, r in enumerate(t.rows):
    print(i, [c.text.strip()[:12] for c in r.cells])
    trPr = r._tr.find(qn('w:trPr'))
    if trPr is not None and i > 0:
        h = trPr.find(qn('w:trHeight'))
        if h is not None:
            trPr.remove(h)

d.save(F)
print('saved')
