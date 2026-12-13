# -*- coding: utf-8 -*-
"""压掉三处版面事故：第1章末尾孤行页、表2.3 注单独成页、末页空白页。"""
import docx
from docx.table import Table
from docx.text.paragraph import Paragraph

F = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d = docx.Document(F)
items = []
def walk(c):
    for ch in c.iterchildren():
        t = ch.tag.split('}')[-1]
        if t == 'p':
            items.append(Paragraph(ch, d))
        elif t == 'tbl':
            for r in Table(ch, d).rows:
                for cc in r.cells:
                    walk(cc._tc)
walk(d.element.body)

def rep(p, old, new=''):
    """跨 run 安全替换：命中后把整段塞进首个 run，其余 run 清空。"""
    if old not in p.text:
        return False
    full = p.text
    pos = full.index(old)
    newfull = full[:pos] + new + full[pos + len(old):]
    runs = p.runs
    runs[0].text = newfull
    for r in runs[1:]:
        r.text = ''
    return True

# ---- 1. 第1章压 2 行 ----
p66 = next(x for x in items if x.text.startswith('同时也存在明显不足'))
assert rep(p66, '，指标常以“流畅”“不卡”描述，难以复现')
assert rep(p66, '，从单一输出走向HID与数据流双模，从出厂校准走向用户自助校准与在线诊断，性能评价也从主观手感转向可测量的时延、丢包与抖动。',
           '，从出厂校准走向用户自助校准与在线诊断，性能评价也从主观手感转向可测量的时延与丢包。')
assert rep(p66, '面向缓变量的采集系统则未考虑回中抖动、扳机线性度等游戏场景特有的问题。',
           '面向缓变量的采集系统则未考虑回中抖动与扳机线性度等游戏特有问题。')
p65 = next(x for x in items if x.text.startswith('综合来看，现有研究提供了三点'))
assert rep(p65, '二是把校准参数与映射曲线保存在终端侧、由上位机下发，比在应用层做补偿更稳定[5][13]',
           '二是把校准参数与映射曲线保存在终端侧、由上位机下发[5][13]')
p67 = next(x for x in items if x.text.startswith('据此，本课题不以提升硬件规格为目标'))
assert rep(p67, '也补上了开源方案在指标与诊断上的空白。', '也补上了开源方案的指标空白。')
print('1 第1章已压约 2 行')

# ---- 2. 表2.3 单元格文字收紧 ----
from docx.oxml.ns import qn
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
T = [x for x in d.element.body.iter(qn('w:tbl'))
     if '任务书底线' in ''.join(y.text or '' for y in x.iter(qn('w:t')))[:120]][0]
def cellp(tc):
    return Paragraph(tc.find(qn('w:p')), d)

edits = [
    ('采样周期≤10 ms（≥100 Hz）；UDP上报≥50帧/s；HID报告1 ms、免驱识别',
     '≤10 ms（≥100 Hz）；UDP ≥50 帧/s；HID 1 ms 免驱'),
    ('有效量化≥10 bit；未校准中位偏差≤5%、校准后≤1%；端点误差≤2%、中点≤1.5%',
     '量化≥10 bit；中位偏差未校准≤5%、校准后≤1%；端点≤2%、中点≤1.5%'),
    ('P50≤20 ms、P95≤30 ms、单帧≤50 ms；连续5 min丢包≤1%；断线判定≤500 ms、重连≤3 s、1帧内回中',
     'P50≤20 ms、P95≤30 ms、单帧≤50 ms；5 min丢包≤1%；断线≤500 ms、重连≤3 s、1帧回中'),
    ('一键校准≤60 s；≥3套配置掉电不丢、上电自动加载；功耗≤2 W、续航≥6 h、低电压提示',
     '一键校准≤60 s；≥3套配置掉电不丢、自动加载；≤2 W、续航≥6 h、低电压提示'),
    ('逻辑分析仪测采样标志翻转或以固件打点替代；上位机统计10 s收帧数；USB抓包核对报告间隔',
     '固件打点或逻辑分析仪测翻转；上位机统计10 s帧数；USB抓包核对间隔'),
    ('秒表计时；反复上下电20次逐项核对；USB电压电流表满电运行至关机；体感倾角以水平台与量角器逐点比对',
     '秒表计时；上下电20次核对；电流表满电运行至关机；倾角以水平台与量角器比对'),
    ('双端时间戳统计1000帧；Wireshark按序号缺口统计；断网10次记恢复时间',
     '双端时间戳统计1000帧；Wireshark按序号缺口统计；断网10次计时'),
]
done = 0
for tr in T.findall(qn('w:tr')):
    for tc in tr.findall(qn('w:tc')):
        p = cellp(tc)
        for old, new in edits:
            if old in p.text:
                rep(p, old, new); done += 1
print('2 表2.3 收紧单元格', done, '处')

# ---- 3. 去掉末尾两个空段 ----
n = 0
while n < 2 and items[-1].text.strip() == '':
    el = items[-1]._element
    el.getparent().remove(el)
    items.pop(); n += 1
print('3 末尾空段已删', n, '个')

d.save(F)
print('saved')

