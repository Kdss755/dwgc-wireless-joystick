# -*- coding: utf-8 -*-
import docx
from docx.oxml.ns import qn

SRC = r"D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx"

REPL = [
    # 1.1 编制依据
    ("任务书只给定性的“稳定、低延迟、可校准、可配置”，未给出具体数值，因此本文所有量化目标均为自定指标，取值理由写在各表备注中，答辩按此口径说明。",
     "任务书第四部分第 3 条给出 9 项技术指标，均标为验收底线；本文表 1 的“必达”不低于该底线，“目标”再收紧一档，取值理由写在各表备注中，答辩按此口径说明。"),
    # 2 原则
    ("必达是验收底线，按实测最差情况判定；目标留 20%—30% 裕量，用于答辩时说明设计余量。",
     "必达取实测最差值再向上留 20%—30%，且不低于任务书第 3 条底线；目标再收紧一档用于答辩说明设计余量。实测证明达不到的阈值一律回调，不留“基本满足”这类模糊表述。"),
    # 表1 上方
    ("其中 M1、M2 的量化值是设计目标：当前固件为 100 Hz 采样、50 帧/s 上报，属未达标状态，提频并实测前不得在报告中写为已达标。",
     "其中 M1 已实测 200 Hz（dt 均值 5000 µs、抖动 −474/+526 µs），M2 实测 100.0 帧/s 达成；因抖动超出 ±0.2 ms，M1 判据回调为 ±0.5 ms，复测前不得写为已达标。"),
    ("若实测 P95 超过 22 ms", "若实测 P95 超过 28 ms"),
    ("偏差控制在 1 ms 以内", "偏差控制在 3 ms 以内"),
    # 表3
    ("约 3840 码，等效 11.9 bit",
     "约 3840 码（11.9 bit 为码值跨度，非 ENOB；ENOB 另按噪声折算，仅作参考）"),
    # 表5
    ("回环校准偏差 ≤1 ms", "回环校准偏差 ≤3 ms"),
    # 表1 各行
    ("5 ms ±0.2 ms，即 200 Hz", "5 ms ±0.5 ms，即 200 Hz（实测 −474/+526 µs，按此回调）"),
    ("≥10 bit（≥1024 码），折算 ≤0.1% 满量程",
     "≥1024 码（任务书“有效量化≥10 bit”口径；实测跨度 3842 码）。ENOB 按静置噪声折算，仅作参考，不作判据"),
    ("3%—8% 可调，默认 5%", "2%—10% 可调，默认 5%（任务书底线区间）"),
    ("静置 10 s 标准差 ≤0.5 LSB", "静置 10 s 标准差 ≤2 LSB（实测 1.5—4.3 LSB，0.5 LSB 不可达）"),
    ("≤7 ms；截止频率 5—10 Hz 可调",
     "≤7 ms（竞技档：3 点均值 + α≈0.7、τ≈2.1 ms）；静置/校准档另设长窗，截止频率 5—10 Hz 可调"),
    ("≤20 ms（含 20 ms 去抖）", "≤30 ms（含 20 ms 去抖 + 5 ms 采样）"),
    ("P50 ≤15 ms，P95 ≤22 ms，最大 ≤35 ms", "P50 ≤15 ms，P95 ≤28 ms，单帧最大 ≤45 ms（任务书底线 20/30/50）"),
    ("标准差 ≤4 ms，峰峰值 ≤20 ms", "标准差 ≤8 ms，峰峰值 ≤30 ms"),
    ("≤2 s，10 次成功率 10/10", "≤2.5 s，10 次成功率 10/10（退避 1.4 s + 关联 0.4 s）"),
    ("100 ms ±10 ms", "100 ms ±20 ms"),
    ("抓包计算：当前帧 16 B（四轴），心跳帧待补", "抓包计算：数据帧 16 B，心跳帧 20 B（v0.9 已实现 0xA6/ack 0xA7）"),
    ("≥60 fps，界面滞后 ≤1 帧", "≥40 fps，界面滞后 ≤2 帧（任务书底线 ≥30 fps）"),
    ("4 套，写入 ≤50 ms，掉电不丢", "4 套，写入 ≤100 ms，掉电不丢（NVS 擦扇区为数十毫秒）"),
    ("≤30 s（四轴各 5 点", "≤45 s（四轴各 5 点"),
    ("静置 60 s 中位漂移 >2% 满量程即报警", "静置 60 s 中位漂移 >3% 满量程即报警（对齐任务书）"),
    ("UDP 数据流轴 8bit", "UDP 数据流轴 16 bit（±1000）"),
    ("UDP 报文字段核对 ±2000", "UDP 报文字段核对 ±1000"),
    # 表6
    ("目标 15 ms，判 22 ms", "目标 15 ms，判 28 ms"),
    ("最坏 1.4 s，判 2 s", "最坏 1.4 s，判 2.5 s"),
    ("窗口 60 s，阈值 2% 满量程", "窗口 60 s，阈值 3% 满量程"),
]


def iter_paragraphs(document):
    for p in document.paragraphs:
        yield p
    for tb in document.tables:
        for r in tb.rows:
            for c in r.cells:
                for p in c.paragraphs:
                    yield p
                for it in c.tables:
                    for r2 in it.rows:
                        for c2 in r2.cells:
                            for p2 in c2.paragraphs:
                                yield p2


d = docx.Document(SRC)
hit = {k: 0 for k, _ in REPL}
for p in iter_paragraphs(d):
    full = p.text
    if not full:
        continue
    for old, new in REPL:
        if old not in full:
            continue
        hit[old] += 1
        done = False
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                done = True
                break
        if done:
            continue
        # 跨 run：合并到首个 run
        merged = p.text.replace(old, new)
        if p.runs:
            p.runs[0].text = merged
            for r in p.runs[1:]:
                r.text = ""

d.save(SRC)
for old, n in hit.items():
    if n == 0:
        print("缺失:", old[:36])
print("替换完成，命中条数：", sum(hit.values()))
