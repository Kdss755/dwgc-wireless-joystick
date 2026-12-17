# -*- coding: utf-8 -*-
import docx, shutil, os

F = r'D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx'
BAK = r'D:\DWGC\_audit\量化书_before1217夜.docx'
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
    p = ps[0]
    set_para(p, text)
    for extra in ps[1:]:
        extra._element.getparent().remove(extra._element)

def row_by_code(tb, code):
    for row in tb.rows:
        if row.cells[0].text.strip().startswith(code):
            return row
    return None

# 0) 日期与 M1 段落
set_para(d.paragraphs[3], '2026 年 11 月（2026-12-17 按实机 v0.9.48 修订）')
set_para(d.paragraphs[14], '指标按编号 M1—M33 排列（验收 31 项，M25、M31 已删），等级栏中“必达”为验收必须满足，“目标”为争取值。测试方法一栏给出的手段均在现有条件下可执行，不依赖专用仪器。M1 已实测 200 Hz（dt 均值 5000 µs；12-13 三屏抖动最好 −46/+49 µs、最差 −808/+806 µs），任务书“采样周期 ≤10 ms（≥100 Hz）”达标；M2 实测 100.0 帧/s 达成。量化改述目标“周期 5 ms 固定、抖动 ≤±0.8 ms”最差一屏略超 6—8 µs，按实测如实记录。')

# 查找表 0
t0 = None
for tb in d.tables:
    if tb.rows and '编号' in tb.rows[0].cells[0].text and '指标' in tb.rows[0].cells[1].text:
        t0 = tb; break
assert t0 is not None

# M1
r = row_by_code(t0, 'M1')
set_cell(r.cells[3], '采样周期 5 ms（200 Hz 达成；任务书 ≤10 ms / ≥100 Hz 达标）；12-13 三屏抖动最好 −46/+49 µs、最差 −808/+806 µs；原 ±0.2 ms 未达，改述目标 ±0.8 ms 最差屏略超 6—8 µs')

# M6
r = row_by_code(t0, 'M6')
set_cell(r.cells[3], '任务书 2%—10% 可调、默认 5%；固件可调 10—400 mV（覆盖 2%—10%）。v0.9.48 出厂四套：p1 竞速 60 mV、p2 精准 90 mV（默认档）、p3 格斗 105 mV、p4 自定义 75 mV；按 1450 mV 半程折算默认档案2约 6.2%、p4 约 5.2%，默认 5% 为近似值')

# M7
r = row_by_code(t0, 'M7')
set_cell(r.cells[3], '静置 10 s 标准差 ≤0.5 LSB（HID 8 bit 输出口径，1 LSB≈15.75 码，0.5 LSB≈7.87 码）；12-13 run6 五轴 σ=0.00 达标')

# M8
r = row_by_code(t0, 'M8')
set_cell(r.cells[3], '群延迟 ≤7 ms（量化目标）；任务书底线 ≤15 ms。实机为单级一阶低通 EMA（α≈0.510、τ=7.0 ms），未加 3 点滑动平均；实测群延迟 4.80 ms、首拍 51.00%、到 90% 约 11.5 ms。滑动平均属主动取舍，报告须说明')

# M12
r = row_by_code(t0, 'M12')
set_cell(r.cells[3], '量化目标 P50 ≤15 / P95 ≤25 / max ≤35 ms；任务书底线 P50 ≤20 / P95 ≤30 / max ≤50 ms。12-12 三轮按轮：1545 轮 2.09/5.48/33.65 达标；1601 2.09/5.11/42.09；1611 2.08/6.83/45.10。按任务书底线三轮均达标；按量化目标 max 仅 1/3 轮达标，记量化未达')

# M14
r = row_by_code(t0, 'M14')
set_cell(r.cells[3], '量化目标 ≤0.5%（5 m 同房间 10 min）；任务书底线：连续 5 min 应用层丢包 ≤1%。12-14 5 m 中位 20.92%，两项均未达；历史最好 0.13—0.172%')

# M15
r = row_by_code(t0, 'M15')
set_cell(r.cells[3], '≤300 ms（任务书 ≤500 ms；ACK_TIMEOUT_MS 200 / LINK_CHK_MS 50，按丢 2 个心跳判定，实测回中 212 ms）')

# M19
r = row_by_code(t0, 'M19')
set_cell(r.cells[4], '抓包计算：数据帧 16 B，心跳帧 16 B（v0.9 已实现 0xA6/ack 0xA7；12-14 订正原写 20 B）')

# M20
r = row_by_code(t0, 'M20')
set_cell(r.cells[3], '≥60 fps，界面滞后 ≤2 帧（任务书底线 ≥30 fps；实测 99.7 Hz）')

# M22
r = row_by_code(t0, 'M22')
set_cell(r.cells[3], '≤45 s（量化目标；可行性目标 ≤30 s、任务书底线 ≤60 s）；12-13 三轮整轮 24.31 / 26.30 / 31.21 s，中位 26.30 s')

# M24
r = row_by_code(t0, 'M24')
set_cell(r.cells[3], '任务书：静置 60 s 中位漂移 >3% 满量程报警、误报 ≤1 次/h；固件实际阈值 60 mV（按 2900 mV 满程≈2% FS，低于 3% 提前告警），12-13 60 s 窗口 0 报警')

# 表3（采集精度换算）：默认 5% 半径行；心跳 20 B 行（表4）
for tb in d.tables:
    for row in tb.rows:
        txt0 = row.cells[0].text.strip()
        if txt0 == '默认 5% 半径':
            set_cell(row.cells[0], '默认 5% 半径（任务书）')
            set_cell(row.cells[2], '中位 ±205 码为按默认 5% 的换算值；实机 v0.9.48 四套预设 60/90/105/75 mV（按 1450 mV 半程约 4.1%/6.2%/7.2%/5.2%），默认档案2=90 mV 约 ±148 码；可调 10—400 mV 覆盖 2%—10%')
        if txt0 == '上行占用':
            set_cell(row.cells[2], '16 B 乘 100 帧/s；加 16 B×10 帧/s 心跳后约 1.76 kB/s（判据 ≤1.8 kB/s）')

# 表12 显示行：GPIO16/17 -> GPIO8/9
for tb in d.tables:
    for row in tb.rows:
        rowtxt = ' '.join(c.text for c in row.cells)
        if 'GPIO16' in rowtxt and 'GPIO17' in rowtxt and 'SSD1306' in rowtxt:
            for c in row.cells:
                if 'GPIO16' in c.text and 'GPIO17' in c.text:
                    set_cell(c, 'SDA 与 MPU6050 共用 GPIO8、SCL 共用 GPIO9（I2C，地址 0x3C；MPU6050 0x68），IIC 地址选择 0x78 或 0x7A')

d.save(F)
print('saved', F)

# 验证打印
d2 = docx.Document(F)
t0 = [tb for tb in d2.tables if tb.rows and '编号' in tb.rows[0].cells[0].text and '指标' in tb.rows[0].cells[1].text][0]
for code in ['M1','M6','M7','M8','M12','M14','M15','M19','M20','M22','M24']:
    r=row_by_code(t0, code)
    print(code, '=>', ' | '.join(' '.join(c.text.split()) for c in r.cells)[:220])
for tb in d2.tables:
    for row in tb.rows:
        t=' '.join(c.text for c in row.cells)
        if ('GPIO8' in t and 'SSD1306' in t) or '默认 5% 半径' in t or row.cells[0].text.strip()=='上行占用':
            print('CHECK:', ' | '.join(' '.join(c.text.split()) for c in row.cells)[:240])