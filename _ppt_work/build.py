# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE

from deck_base import (
    GEN, ASSETS, INK, INK2, MUTED, LINE, LINE2, PAPER, WHITE, SCHOOL,
    SCHOOL_D, SCHOOL_T, TEAL, AMBER, GHOST, GHOST2, CN, MONO, SW, SH, px,
    textbox, write, rect, card, dither_bar, arrow_down, arrow_right, rule,
    pic, page_bg, header, footer, pixel_steps, pixel_dots,
)
from deck_table import ptable

TOTAL = 20
prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
BLANK = prs.slide_layouts[6]


def new_slide(kind='content'):
    s = prs.slides.add_slide(BLANK)
    page_bg(s, kind)
    return s


# ============================================================ 01 封面
def s01():
    s = new_slide('cover')
    # 右侧校色面板
    rect(s, 800, 0, 480, 750, fill=SCHOOL)
    dither_bar(s, 800, 0, 480, 16, cell=16, color=SCHOOL_D)
    pic(s, 'ic_joystick_2.png', 832, 96, h=92)
    write(s, 832, 210, 400, 16, 'CQUST · IOT 2023', size=10, color=SCHOOL_T,
          bold=True, font=MONO, spc=2.4)
    write(s, 828, 236, 420, 130, '33', size=118, color=WHITE, bold=True,
          font=MONO, lh=0.9)
    write(s, 832, 372, 400, 22, '项量化指标', size=15, color=WHITE, bold=True, spc=2)
    rule(s, 832, 406, 180, SCHOOL_T, 1.0)
    write(s, 832, 420, 400, 80,
          [('26 项必达 · 7 项目标', {'size': 11, 'color': SCHOOL_T}),
           ('7 组分类 · 每项可测可判', {'size': 11, 'color': SCHOOL_T}),
           ('M1 — M33', {'size': 11, 'color': SCHOOL_T, 'font': MONO})], lh=1.9)
    dither_bar(s, 800, 690, 480, 10, cell=10, color=SCHOOL_D)

    # 左侧
    rect(s, 58, 38, 66, 66, fill=WHITE, line=LINE2, lw=1.0)
    pic(s, 'logo_school.png', 64, 44, h=54)
    write(s, 134, 50, 520, 20, '重庆科技大学', size=15, color=INK, bold=True, spc=1.2)
    write(s, 134, 74, 560, 18, '计算机科学与工程学院（人工智能学院）', size=9.5, color=MUTED)

    write(s, 64, 178, 700, 16, '毕业设计（论文）· 项目可行性论证 · 结论先行', size=10.5,
          color=SCHOOL, bold=True, spc=1.2)
    write(s, 64, 202, 720, 60, '无线体感游戏摇杆系统', size=42, color=INK, bold=True, lh=1.05)
    write(s, 64, 264, 720, 60, '设计与实现', size=42, color=INK, bold=True, lh=1.05)

    rect(s, 64, 350, 8, 26, fill=SCHOOL)
    write(s, 84, 348, 680, 30, '可行性结论：可行，建议立项', size=20, color=SCHOOL, bold=True)

    chips = ['ESP32-S3 单主控', '200 Hz 采样', '100 帧/s 上报', '33 项指标']
    x = 64
    for c in chips:
        w = 22 + sum(13.6 if '\u4e00' <= ch <= '\u9fff' else 7.8 for ch in c)
        rect(s, x, 398, w, 30, fill=WHITE, line=LINE2, lw=1.0)
        write(s, x + 11, 405, w - 16, 18, c, size=9.5, color=INK2, font=MONO, bold=True)
        x += w + 10

    meta = [('学　生', '李阳'), ('学　号', '2025520957'),
            ('专业班级', '物联网工程（3+2）2023-01'), ('指导教师', '刘昶　王阳')]
    yy = 470
    for i, (k, v) in enumerate(meta):
        col = 0 if i % 2 == 0 else 1
        row = i // 2
        X = 64 + col * 350
        Y = yy + row * 42
        write(s, X, Y, 70, 14, k, size=8.5, color=MUTED, font=MONO, spc=1.2)
        write(s, X + 74, Y - 3, 300, 20, v, size=12, color=INK, bold=(col == 0))
    write(s, 64, 562, 300, 16, '2026 年 12 月 15 日', size=9.5, color=MUTED, font=MONO, spc=1)


# ============================================================ 02 结论先行
def s02():
    s = new_slide()
    header(s, 'EXECUTIVE SUMMARY', '结论：本课题可行，建议立项', 'P.02')
    write(s, 64, 136, 1152, 50,
          '把可行性拆成三个互不重叠、合起来覆盖全部要件的问题：值不值得做、做不做得成、做成能否被证明。'
          '三问都有据，故结论为可行——这也是后面全部内容的主干。',
          size=12.5, color=INK2, lh=1.65)

    cards = [
        ('01 · 必要性', '值不值得做',
         '摇杆是手柄里最基础的模拟量输入，采样精度、回中一致性与延迟直接放大为可见的抖动；'
         '商用方案封闭、开源方案缺可复现口径，需求侧空位明确。',
         '缺口：体验 · 生态 · 验证', 'WHY'),
        ('02 · 可行性', '做不做得成',
         'ESP32-S3 单芯片承担采集、滤波、无线与 USB 枚举；器件全部到货、全程免焊接；'
         '四层架构互不依赖，链路中断时终端仍可本地输出。',
         '路径：方案 · 条件 · 进度', 'HOW'),
        ('03 · 可验收', '做成能否被证明',
         '33 项指标逐条给出目标值、测量方法与判定阈值；数据按“日期—工况—指标编号”归档，'
         '报告里每个数字都能回查到原始记录。',
         '证据：指标 · 口径 · 归档', 'PROOF'),
    ]
    for i, (eyebrow, title, body, foot, tag) in enumerate(cards):
        x = 64 + i * 392
        card(s, x, 206, 368, 306)
        write(s, x + 24, 224, 320, 14, eyebrow, size=9.5, color=SCHOOL, bold=True,
              font=MONO, spc=1.6)
        write(s, x + 24, 248, 320, 30, title, size=20, color=INK, bold=True)
        dither_bar(s, x + 24, 288, 44, 4, cell=4, color=SCHOOL)
        write(s, x + 24, 304, 320, 130, body, size=11, color=INK2, lh=1.75)
        rect(s, x + 1, 448, 366, 63, fill=SCHOOL_T)
        write(s, x + 24, 460, 320, 16, foot, size=11, color=SCHOOL_D, bold=True)
        write(s, x + 24, 480, 320, 14, tag, size=8.5, color=MUTED, font=MONO, spc=1.4)

    rect(s, 64, 540, 1152, 84, fill=INK)
    write(s, 88, 552, 1100, 16, '归 纳', size=9, color=SCHOOL_T, bold=True, font=MONO, spc=2.4)
    write(s, 88, 574, 1104, 42,
          '必要性（价值成立）＋ 可行性（路径可达）＋ 可验收（结果可证）＝ 可行立项；'
          '三组论据互不重叠，且覆盖可行性论证的全部要件。',
          size=12.5, color=WHITE, lh=1.5)
    footer(s, 2)


# ============================================================ 03 目录
def s03():
    s = new_slide()
    header(s, 'CONTENTS', '四个问题，一条结论线', 'P.03')

    # 金字塔结构图
    apex = (230, 152, 160, 52)
    rect(s, *apex, fill=SCHOOL)
    write(s, apex[0], apex[1] + 16, apex[2], 20, '结　论', size=12, color=WHITE,
          bold=True, align=PP_ALIGN.CENTER, spc=2)
    # 连接线
    rect(s, 309, 204, 2, 24, fill=LINE2)
    rect(s, 138, 228, 344, 2, fill=LINE2)
    boxes = [('01', '必要性', 64), ('02', '可行性', 236), ('03', '可验收', 408)]
    for no, name, x in boxes:
        rect(s, x + 73, 228, 2, 26, fill=LINE2)
        rect(s, x, 254, 148, 76, fill=WHITE, line=INK, lw=1.25)
        write(s, x, 266, 148, 16, no, size=9, color=SCHOOL, bold=True, font=MONO,
              align=PP_ALIGN.CENTER, spc=1.6)
        write(s, x, 288, 148, 24, name, size=14, color=INK, bold=True,
              align=PP_ALIGN.CENTER)
    write(s, 64, 348, 560, 40, '金字塔原理：结论先行，论据互斥且穷尽（MECE）；不按报告章节顺序照搬。',
          size=9.5, color=MUTED, lh=1.7)

    write(s, 64, 420, 520, 120,
          '为什么重排？评审关心的不是“作者写了多少页”，而是“结论能不能立住、每个论据能不能各自站住”。'
          '因此全篇只回答四句话：值不值得做、做不做得成、怎么证明做成了、建议是什么。',
          size=10.5, color=INK2, lh=1.9)

    # 右侧条目
    items = [
        ('01', '为什么值得做', '需求侧三个缺口：体验、生态、验证；四类方案对比出空位。', 'P.04 — P.07'),
        ('02', '凭什么做得成', '四层架构、六个难点对策、四类条件、四周排期与三条兜底。', 'P.08 — P.13'),
        ('03', '怎么证明做成了', '33 项指标、统一口径、延迟预算与六件交付物。', 'P.14 — P.18'),
        ('04', '结论与建议', '三条结论收敛为立项建议，并给出前三周的执行顺序。', 'P.19 — P.20'),
    ]
    y = 140
    for no, title, desc, rng in items:
        rect(s, 640, y, 2, 96, fill=LINE2)
        write(s, 664, y + 6, 60, 30, no, size=20, color=SCHOOL, bold=True, font=MONO)
        write(s, 728, y + 8, 320, 26, title, size=16, color=INK, bold=True)
        write(s, 728, y + 40, 380, 40, desc, size=10.5, color=INK2, lh=1.6)
        write(s, 1080, y + 8, 136, 16, rng, size=9, color=MUTED, font=MONO,
              align=PP_ALIGN.RIGHT, spc=0.8)
        y += 116
    footer(s, 3)


# ============================================================ 章节页
def section(no, title, line, tags, page):
    s = new_slide('section')
    # 右侧像素阶梯（对角块）
    for j in range(7):
        for i in range(6):
            if i <= 5 - j:
                rect(s, 940 + i * 40, 116 + j * 40, 32, 32,
                     fill=(SCHOOL if (i == 5 - j) else SCHOOL_D))
    write(s, 64, 92, 300, 16, 'PART %s' % no, size=10, color=SCHOOL, bold=True,
          font=MONO, spc=3)
    write(s, 54, 116, 620, 190, no, size=132, color=SCHOOL_D, bold=True, font=MONO, lh=1.0)
    write(s, 48, 108, 620, 190, no, size=132, color=SCHOOL, bold=True, font=MONO, lh=1.0)
    write(s, 64, 330, 640, 44, title, size=36, color=WHITE, bold=True, spc=1.5)
    rect(s, 64, 402, 80, 4, fill=SCHOOL)
    write(s, 64, 424, 660, 60, line, size=12, color=GHOST, lh=1.7)
    x = 64
    for t in tags:
        w = 26 + len(t) * 14
        rect(s, x, 520, w, 30, fill=None, line=SCHOOL, lw=1.0)
        write(s, x + 13, 527, w - 20, 16, t, size=9.5, color=SCHOOL, font=MONO, bold=True)
        x += w + 10
    write(s, 64, 690, 300, 14, 'P.%02d' % page, size=9, color=SCHOOL, font=MONO,
          bold=True, spc=1.4)


# ============================================================ 05 需求缺口
def s05():
    s = new_slide()
    header(s, '01 / NEED · GAP ANALYSIS', '三个缺口：体验、生态、验证', 'P.05')
    data = [
        ('体验缺口', 'GAME FEEL',
         '摇杆同时承担方向、力度与行程的连续表达；采样精度、回中一致性与响应延迟，任一处失控都会在'
         '射击、竞速、格斗中被放大为可见的抖动与延迟。',
         '用户只能用“流畅 / 不卡”描述，无法定位环节。'),
        ('生态缺口', 'ECOSYSTEM',
         '原厂手柄以私有协议通信，协议与固件均不公开，校准与映射参数不对用户开放；'
         '第三方只能授权或逆向接入。',
         '出现漂移只能整机更换，无法自助校准。'),
        ('验证缺口', 'MEASUREMENT',
         '开源 DIY 多停在“能连通”，缺少对采样同步、滤波延迟、死区形状与映射误差的系统处理，'
         '指标常以主观描述代替。',
         '结果难以复现，也无法横向比较。'),
    ]
    for i, (name, tag, body, tail) in enumerate(data):
        x = 64 + i * 392
        card(s, x, 148, 368, 246)
        write(s, x + 24, 166, 300, 14, tag, size=8.5, color=MUTED, bold=True,
              font=MONO, spc=1.8)
        write(s, x + 24, 186, 320, 26, name, size=17, color=INK, bold=True)
        write(s, x + 24, 222, 320, 112, body, size=10.5, color=INK2, lh=1.8)
        dither_bar(s, x + 24, 344, 320, 2, cell=2, color=LINE2)
        write(s, x + 24, 354, 320, 32, '→ ' + tail, size=9.5, color=SCHOOL, lh=1.5)

    rect(s, 64, 414, 1152, 62, fill=SCHOOL_T, line=SCHOOL, lw=1.0)
    rect(s, 64, 414, 6, 62, fill=SCHOOL)
    write(s, 88, 426, 1104, 40,
          '缺口即机会：把“输出稳定”拆成可测量、可复现的工程指标，是本题立得住的第一个理由。',
          size=13, color=SCHOOL_D, bold=True, lh=1.5)

    write(s, 64, 502, 300, 16, '课题定位', size=9.5, color=SCHOOL, bold=True,
          font=MONO, spc=2)
    rule(s, 64, 524, 1152, LINE2, 1.0)
    pos = [('①', '小帧高频上报条件下的稳定性', '采样 5 ms、上报 100 帧/s、16 B 定长帧，把抖动压到 0.5 码以内'),
           ('②', '少仪器条件下的可校准性', '五点校准 + 漂移检测，用实测数据而非手感证明精度')]
    for i, (n, h, d) in enumerate(pos):
        x = 64 + i * 584
        write(s, x, 538, 30, 30, n, size=17, color=SCHOOL, bold=True)
        write(s, x + 34, 538, 500, 24, h, size=13, color=INK, bold=True)
        write(s, x + 34, 566, 500, 40, d, size=10.5, color=INK2, lh=1.6)
    footer(s, 5)


# ============================================================ 06 方案对比
def s06():
    s = new_slide()
    header(s, '01 / NEED · LANDSCAPE', '四类方案摆在一起，空位就出来了', 'P.06')
    rows = [
        ['方案类型', '典型实现', '输出方式', '校准与配置', '主要局限'],
        ['商用无线手柄', 'Xbox / PlayStation / Switch 原厂', '私有 2.4 GHz\n或蓝牙 HID',
         '产线校准，用户不可调', '协议封闭，漂移只能整机更换'],
        ['开源 DIY 手柄', 'nRF52 或 ESP32 自制', '蓝牙 HID\n或串口',
         '需重新烧录固件改参数', '延迟与抖动偏大，缺少诊断手段'],
        ['无线数据采集系统', 'ESP32 + 传感器 + 上位机', 'UDP / TCP\n自定义帧',
         '上位机可配置，终端少有校准', '面向缓变量，未处理死区与映射'],
        ['本课题方案', 'ESP32-S3 + 三只 KY-023\n+ Qt / Android', 'USB HID\n与 UDP 双模',
         '一键校准、四套配置掉电保存、\n云端档案备份、漂移检测', '单套样机，未验证量产一致性'],
    ]
    ptable(s, 64, 148, [156, 300, 150, 268, 278], rows, row_h=62, head_fs=10.5,
           fs=10, header_h=38,
           fs_map=[10.5, 10, 10, 10, 10])
    # 高亮本课题行
    rect(s, 64, 148 + 38 + 62 * 3, 1152, 62, fill=None, line=SCHOOL, lw=1.75)

    write(s, 64, 452, 400, 16, '三点可借鉴', size=9.5, color=SCHOOL, bold=True,
          font=MONO, spc=2)
    tips = [('单芯片闭环', '集成无线 MCU 同时完成采集与通信，硬件复杂度显著下降'),
            ('参数留在终端', '校准参数与映射曲线存终端、由上位机下发，比应用层补偿更稳'),
            ('稳定性靠配置', '固定信道、关闭省电、缩短帧长，比提高发射功率更有效')]
    for i, (h, d) in enumerate(tips):
        x = 64 + i * 392
        rect(s, x, 476, 368, 88, fill=WHITE, line=LINE2, lw=1.0)
        write(s, x + 18, 490, 330, 20, '0%d  %s' % (i + 1, h), size=11.5, color=INK, bold=True)
        write(s, x + 18, 514, 330, 40, d, size=9.5, color=INK2, lh=1.6)
    write(s, 64, 584, 1152, 40,
          '所以本题既不重复商用方案、也不重复开源方案：把口径与诊断补上——两级滤波抑制抖动、圆形死区与分段映射改善边缘跳变、双端时间戳把延迟拆到环节。',
          size=10.5, color=SCHOOL_D, bold=True, lh=1.6)
    footer(s, 6)


# ============================================================ 07 教学价值
def s07():
    s = new_slide()
    header(s, '01 / NEED · CURRICULUM', '一条链路覆盖四门核心课', 'P.07')
    cols = [
        ('硬件', '模拟前端', ['电阻分压与电平匹配', '电源管理与轨压监测', '免焊接插接装配', 'SSD1306 与 I²C 时序']),
        ('嵌入式', '实时信号处理', ['ADC 多通道调度', '定时器中断与任务划分', '中位值 / 滑动平均 / 低通', 'NVS 写入与 USB 枚举']),
        ('通信', '链路与协议', ['UDP 帧协议设计', '心跳与三级退避重连', '丢包与时延统计', 'MQTT 档案同步 + HTTP 分片升级']),
        ('应用', '上位机与移动端', ['Qt Widgets 界面', 'QtCharts 实时曲线', '配置档案 JSON 校验', 'Android 端参数下发']),
    ]
    for i, (name, sub, items) in enumerate(cols):
        x = 64 + i * 292
        rect(s, x, 150, 276, 96, fill=SCHOOL_T, line=LINE2, lw=1.0)
        write(s, x + 20, 166, 240, 14, '0%d' % (i + 1), size=9, color=SCHOOL, bold=True,
              font=MONO, spc=1.6)
        write(s, x + 20, 186, 240, 24, name, size=16, color=INK, bold=True)
        write(s, x + 20, 214, 240, 18, sub, size=10, color=SCHOOL_D)
        rect(s, x, 246, 276, 210, fill=WHITE, line=LINE2, lw=1.0)
        yy = 262
        for it in items:
            rect(s, x + 20, yy + 6, 5, 5, fill=SCHOOL)
            write(s, x + 34, yy, 226, 40, it, size=10, color=INK2, lh=1.5)
            yy += 46

    rect(s, 64, 480, 1152, 76, fill=INK)
    write(s, 88, 494, 1104, 24, '综合训练价值：比单一功能小系统更接近真实产品的完整链路。',
          size=13, color=WHITE, bold=True)
    write(s, 88, 522, 1104, 20,
          '难点不在单个模块，而在模块之间的时序与口径：采样节拍、滤波延迟、上报周期与断线判定共用一条时间轴。',
          size=10.5, color=SCHOOL_T, lh=1.5)
    write(s, 64, 578, 1152, 40,
          '按“先定量、再实现、后验证”的顺序推进：指标先冻结，实现有依据，验收有数据——这正是工程训练要检验的能力。',
          size=11, color=INK2, lh=1.6)
    footer(s, 7)


# ============================================================ 09 架构
def s09():
    s = new_slide()
    header(s, '02 / FEASIBILITY · ARCHITECTURE', '四层架构：单向上报，配置下行', 'P.09')

    # 云
    rect(s, 64, 148, 560, 62, fill=SCHOOL_T, line=SCHOOL, lw=1.25)
    write(s, 64, 160, 560, 18, '④ 云平台配置层', size=12, color=SCHOOL_D, bold=True,
          align=PP_ALIGN.CENTER)
    write(s, 64, 182, 560, 18, 'OneNET · MQTT 档案同步 · HTTP 分片升级（不进实时通路）',
          size=9, color=MUTED, align=PP_ALIGN.CENTER, font=MONO)
    arrow_down(s, 200, 214, 26)
    arrow_down(s, 488, 214, 26, color=LINE2)

    # 上位机 / 移动端
    hosts = [(64, '③ 上位机  Qt 6 / C++', '实时曲线 · 坐标十字 · 参数面板 · CSV 记录'),
             (352, '③ 移动端  Qt for Android', '参数下发 · 校准引导 · 配置备份')]
    for x, h, d in hosts:
        rect(s, x, 244, 272, 66, fill=WHITE, line=INK, lw=1.25)
        write(s, x + 12, 254, 248, 18, h, size=10.5, color=INK, bold=True)
        write(s, x + 12, 276, 248, 26, d, size=8.5, color=MUTED, lh=1.4)
    arrow_down(s, 200, 314, 24)

    # 链路
    rect(s, 64, 340, 560, 62, fill=INK)
    write(s, 64, 352, 560, 18, '② 无线链路层　2.4 GHz Wi-Fi（UDP）', size=11.5, color=WHITE,
          bold=True, align=PP_ALIGN.CENTER)
    write(s, 64, 374, 560, 18, '数据帧 100 帧/s · 心跳 10 帧/s · 断线判定 300 ms · 三级退避重连',
          size=8.5, color=SCHOOL_T, align=PP_ALIGN.CENTER, font=MONO)
    arrow_down(s, 200, 406, 26)

    # 终端
    rect(s, 64, 434, 560, 170, fill=WHITE, line=INK, lw=1.5)
    write(s, 64, 446, 560, 18, '① 终端采集与输出层　ESP32-S3-WROOM-1', size=11.5, color=INK,
          bold=True, align=PP_ALIGN.CENTER)
    inner = [('三只 KY-023', '四轴 + 扳机'), ('三只微动按键', '内部上拉 · 计数消抖'),
             ('USB HID 手柄', '1 ms 轮询免驱'), ('0.96" OLED', '轨电压 · 链路'),
             ('1∶1 分压监测', 'GPIO5 · 3V3 轨'), ('NVS 参数分区', '4 套配置')]
    for i, (h, d) in enumerate(inner):
        cx = 76 + (i % 3) * 180
        cy = 474 + (i // 3) * 60
        rect(s, cx, cy, 168, 52, fill=PAPER, line=LINE2, lw=1.0)
        write(s, cx + 10, cy + 8, 148, 16, h, size=9.5, color=INK, bold=True)
        write(s, cx + 10, cy + 28, 148, 16, d, size=8, color=MUTED)

    # 右栏说明
    notes = [('相对独立', '四层各自成模块，链路中断时终端仍保持本地输出与本地显示。'),
             ('单向为主', '数据自下而上单向上报，配置自上而下按需下发，不设双向握手。'),
             ('云端不插手', '云只保存档案与升级包；实时数据恒走本地 UDP，平台故障不影响操作。')]
    y = 152
    for h, d in notes:
        rect(s, 664, y, 4, 62, fill=SCHOOL)
        write(s, 684, y - 2, 500, 20, h, size=12.5, color=INK, bold=True)
        write(s, 684, y + 24, 500, 40, d, size=10, color=INK2, lh=1.65)
        y += 88

    rect(s, 664, 424, 552, 96, fill=SCHOOL_T, line=SCHOOL, lw=1.0)
    write(s, 684, 438, 512, 18, '网络前提：校园网开启客户端隔离', size=11, color=SCHOOL_D, bold=True)
    write(s, 684, 462, 512, 50,
          '终端以 AP 模式自建热点 DWGC-AP（2.4 GHz、固定信道），上位机与手机连入后固定地址 192.168.4.2，收发同端口 4210。',
          size=9.5, color=INK2, lh=1.6)

    write(s, 664, 540, 552, 60,
          '四周内可完成联调：Arduino 框架（esp32 core 3.3.x）的 ADC / Wi-Fi / HID / NVS 均有成熟示例，USB 栈基于内置 TinyUSB。',
          size=10, color=INK2, lh=1.65)
    footer(s, 9)


# ============================================================ 10 六个关键问题
def s10():
    s = new_slide()
    header(s, '02 / FEASIBILITY · KEY ISSUES', '六个关键问题，每个都有对策与判据', 'P.10')
    rows = [
        ['关键问题', '为什么难', '对策', '判据'],
        ['多路模拟量\n同步采集', '逐通道阻塞读会引入坐标畸变；采样与发送同循环时，Wi-Fi 阻塞会拉长周期',
         '定时器中断触发，中断内只置标志；采样、处理、发送分属不同任务，固件时间戳统计实际周期', '5 ms ±0.2 ms\n（M1）'],
        ['滤波与死区的\n折中', '平滑与延迟是一对矛盾：点数越多抖动越小、群延迟越大',
         '3 点滑动平均串联一阶低通（τ=7 ms、α≈0.51）；圆形死区按半径判定，默认 5%、2—10% 分档',
         '群延迟 ≤7 ms\n（M8）'],
        ['校准与坐标\n映射', '同型号摇杆零点与极值分散，出厂标定覆盖不了个体差异',
         '五点校准（四轴中位 + 四向极值、扳机三点）；以中位分界的分段线性映射，正负半程分别归一化',
         '端点 ≤2%\n中点 ≤1.5%（M9）'],
        ['低延迟与\n断线处理', '难点在延迟尾部：信道争用、省电与驱动调度造成偶发尖峰',
         '16 B 定长帧；关闭省电、固定信道；上报与心跳分离；连续丢 3 个心跳判为断线，1 帧内回中',
         'P95 ≤22 ms（M12）\n重连 ≤2 s（M16）'],
        ['双模输出与\n协议兼容', 'HID 报告描述符必须与轴数、位宽、按键位域严格一致',
         'TinyUSB 内置描述符：1 ms 轮询、8 位轴（−127…+127）；先用 USB 抓包核对报告长度与字段顺序',
         '免驱识别\n（M26）'],
        ['存储、电源与\n异常管理', 'NVS 写扇区会阻塞数十毫秒；无电量计芯片，只有 1∶1 分压',
         '写入放独立任务、双副本加校验和；分压监测 3V3 轨，OLED 显示轨电压与 EXT/LOW 状态',
         '写入 ≤50 ms（M21）\n<2.9 V 报警（M27）'],
    ]
    ptable(s, 64, 148, [140, 306, 462, 244], rows, row_h=66, head_fs=10.5, fs=9.5,
           header_h=38, fs_map=[10.5, 9.5, 9.5, 9.5])
    write(s, 64, 602, 1152, 32,
          '六个问题共用一条时间轴：采样节拍、滤波延迟、上报周期与断线判定，任一处估算偏差都会累积到端到端延迟。',
          size=10.5, color=SCHOOL_D, bold=True, lh=1.5)
    footer(s, 10)


# ============================================================ 11 信号链
def s11():
    s = new_slide()
    header(s, '02 / FEASIBILITY · SIGNAL CHAIN', '七步流水线，三个换算决定指标能否成立', 'P.11')
    steps = [('01', '定时采样', '5 ms · 200 Hz'), ('02', '平滑去抖', '中位值 + 3 点平均'),
             ('03', '一阶低通', 'τ=7 ms · α≈0.51'), ('04', '圆形死区', '默认 5%（2—10%）'),
             ('05', '校准映射', '五点 · 分段线性'), ('06', '归一化', '−1000…+1000'),
             ('07', '帧封装', '16 B · 序号递增')]
    w, gap = 148, 12
    for i, (no, name, arg) in enumerate(steps):
        x = 64 + i * (w + gap)
        rect(s, x, 152, w, 84, fill=WHITE, line=INK, lw=1.25)
        write(s, x + 12, 162, 60, 14, no, size=8.5, color=SCHOOL, bold=True, font=MONO, spc=1.2)
        write(s, x + 12, 182, w - 20, 20, name, size=12, color=INK, bold=True)
        write(s, x + 12, 206, w - 20, 20, arg, size=8, color=MUTED, font=MONO)
        if i < 6:
            pixel_dots(s, x + w + 2, 192, n=3, unit=2, gap=2, color=SCHOOL)

    conv = [
        ('3840  ≈  11.9 bit', '有效码数 ≠ 理论 12 位',
         '片上 ADC 在 11 dB 衰减下约 3100 mV 即饱和，KY-023 两端另有 0.1—0.2 V 死行程；'
         '实际可用码数约 3840。指标按“有效码数”判定（M3），不按理论位数。'),
        ('α ≈ 0.51  →  4.8 ms', '按 τ=7 ms 反算群延迟',
         '200 Hz 采样下的一阶低通系数；串联 3 点滑动平均后群延迟仍 ≤7 ms（M8），'
         '静置标准差压到 0.5 码以内（M7）。平滑与延迟在这里被显式交换。'),
        ('16 B × 100 = 1.6 kB/s', '含心跳约 1.8 kB/s',
         '相对 2.4 GHz Wi-Fi 实际吞吐有 300 倍以上裕量；因此丢包的主因不是带宽，'
         '而是信道拥塞与终端省电（M14）。'),
    ]
    for i, (big, sub, body) in enumerate(conv):
        x = 64 + i * 392
        card(s, x, 268, 368, 208)
        write(s, x + 24, 286, 320, 30, big, size=17, color=SCHOOL, bold=True, font=MONO)
        write(s, x + 24, 320, 320, 16, sub, size=9, color=MUTED, font=MONO, spc=1.2)
        write(s, x + 24, 344, 320, 116, body, size=9.8, color=INK2, lh=1.75)

    rect(s, 64, 500, 1152, 62, fill=INK)
    write(s, 88, 512, 1100, 40,
          '指标不是拍出来的：每一项都能从器件手册与公式反算，再交给实测判定——这是“可验收”能成立的前提。',
          size=12.5, color=WHITE, bold=True, lh=1.5)
    write(s, 64, 580, 1152, 40,
          '左起第 3 步到第 5 步决定手感，第 6 步到第 7 步决定协议；工艺参数与协议字段都在两端严格对齐，改动必须留痕。',
          size=10, color=MUTED, lh=1.6)
    footer(s, 11)


# ============================================================ 12 条件
def s12():
    s = new_slide()
    header(s, '02 / FEASIBILITY · RESOURCES', '四类条件均已就位，可直接开工', 'P.12')
    rows = [
        ['类别', '配置内容', '来源与状态'],
        ['工具书', 'ESP32-S3 技术参考手册与模组规格书、USB HID 类规范、Qt 开发文档、\n模拟电路与传感器资料',
         '乐鑫与 USB-IF 官方文档\n（本地 PDF，已归档）'],
        ['软件', 'Arduino IDE 2.3.11 + esp32 core 3.3.10（ESP-IDF 5.3 备选）、Qt 6.10.3 + Qt Creator、\nMinGW 13.1、Qt for Android + JDK 21、Wireshark、Python 3.13',
         '开源软件与官方安装包\n（已安装并验证编译）'],
        ['硬件', 'YD-ESP32-S3 开发板 1 块、KY-023 摇杆 3 只、微动按键 3 只、0.96" SSD1306 1 块、\n1 kΩ 电阻 2 只、830 孔面包板与杜邦线 1 套、5 V/2.4 A 适配器',
         '已有模块与自购耗材\n（全部到货、逐件核对）'],
        ['仪器', '计算机、手机、10000 mAh 移动电源、逻辑分析仪、USB 电压电流表、万用表、\n卷尺与电子秤',
         '实验室借用与自备\n（测试前统一校准）'],
    ]
    ptable(s, 64, 148, [110, 720, 322], rows, row_h=66, head_fs=10.5, fs=9.5,
           header_h=36, fs_map=[10, 9.5, 9.5])

    kpis = [('8', '类器件', '全部到货、免焊接'),
            ('6', '套软件', '已安装并跑通编译'),
            ('6', '台仪器', '实验室可借'),
            ('120', '元预算', '仅补耗材')]
    for i, (n, u, d) in enumerate(kpis):
        x = 64 + i * 292
        rect(s, x, 470, 276, 78, fill=WHITE, line=LINE2, lw=1.0)
        write(s, x + 18, 480, 240, 34, n, size=24, color=SCHOOL, bold=True, font=MONO)
        write(s, x + 80, 486, 180, 20, u, size=10.5, color=INK, bold=True)
        write(s, x + 18, 520, 240, 18, d, size=9, color=MUTED)

    rect(s, 64, 572, 1152, 56, fill=SCHOOL_T, line=SCHOOL, lw=1.0)
    write(s, 88, 586, 1104, 36,
          '关键约束已核实：5 V 排针经防反灌二极管后带不动 2 kΩ 负载 → 分压上端接 3V3 轨，读数 ×2 还原。',
          size=11, color=SCHOOL_D, bold=True, lh=1.4)
    footer(s, 12)


# ============================================================ 13 进度与风险
def s13():
    s = new_slide()
    header(s, '02 / FEASIBILITY · SCHEDULE & RISK', '四周排期 + 三条兜底，第三周末是决策点', 'P.13')
    weeks = [('W1', '器件核验与接线', 'ADC 与按键跑通', '冻结 M1—M3、M6 实测值与死区默认档'),
             ('W2', '滤波 · 映射 · 帧协议', 'HID 输出跑通', '冻结 M4—M11、M26 实现参数'),
             ('W3', '无线链路 · 上位机 · 移动端', '首轮实测', '冻结 M12—M20 首轮实测值；兜底决策'),
             ('W4', '校准 · 诊断 · 电源管理', '整机测试与报告', '冻结 M21—M33 实测与最终判定')]
    for i, (w_, work, out, freeze) in enumerate(weeks):
        x = 64 + i * 292
        head = SCHOOL if i < 3 else SCHOOL_D
        rect(s, x, 148, 276, 34, fill=head)
        write(s, x + 16, 155, 60, 20, w_, size=11, color=WHITE, bold=True, font=MONO, spc=1.4)
        write(s, x + 62, 157, 200, 18, '第 %d 周' % (i + 1), size=9, color=SCHOOL_T)
        rect(s, x, 182, 276, 96, fill=WHITE, line=LINE2, lw=1.0)
        write(s, x + 14, 192, 248, 34, work, size=10.5, color=INK, bold=True, lh=1.4)
        write(s, x + 14, 228, 248, 18, '产出：' + out, size=9, color=SCHOOL_D, bold=True)
        write(s, x + 14, 248, 248, 26, freeze, size=8.5, color=MUTED, lh=1.4)
        if i < 3:
            rect(s, x + 278, 228, 10, 2, fill=LINE2)

    write(s, 64, 296, 400, 16, '三条兜底', size=9.5, color=SCHOOL, bold=True, font=MONO, spc=2)
    backs = [('① 双模输出受阻', '第三周末若 Wi-Fi 与 HID 仍未同时跑通，改“UDP 上报 + 串口转 HID”的备用路径：指标不变，只调实现方式。'),
             ('② 云端不可达', '若平台配额或网络条件受限，退回纯本地方案：四套档案走 JSON 导出导入，指标相应放宽并在报告中说明。'),
             ('③ 时序漂移', 'esp32 core 版本在开工时锁定（3.3.10）；换版本等于换一套时序，此前实测数据作废。')]
    for i, (h, d) in enumerate(backs):
        x = 64 + i * 392
        card(s, x, 320, 368, 148)
        write(s, x + 24, 338, 320, 20, h, size=12.5, color=INK, bold=True)
        dither_bar(s, x + 24, 364, 36, 3, cell=3, color=SCHOOL)
        write(s, x + 24, 378, 320, 80, d, size=9.8, color=INK2, lh=1.75)

    rect(s, 64, 492, 1152, 74, fill=INK)
    write(s, 88, 504, 1104, 18, '指 标 冻 结', size=9, color=SCHOOL_T, bold=True, font=MONO, spc=2.4)
    write(s, 88, 526, 1104, 30,
          '第一周冻结指标，之后每周冻结参数：测试数据当日归档，报告图表由脚本从原始数据生成，保证换机或重装后可复现。',
          size=11.5, color=WHITE, lh=1.4)
    write(s, 64, 586, 1152, 40,
          '工作量与工期匹配：难点集中在联调与测试，而非单个模块——这也是把第三周末设为兜底决策点的原因。',
          size=10.5, color=MUTED, lh=1.6)
    footer(s, 13)


# ============================================================ 15 指标体系
def s15():
    s = new_slide()
    header(s, '03 / PROOF · METRICS', '33 项指标，7 组分类，26 项必达', 'P.15')
    tot = [('33', '项指标总量'), ('26', '项必达（验收底线）'), ('7', '项目标（留 20—30% 裕量）')]
    for i, (n, d) in enumerate(tot):
        x = 64 + i * 392
        rect(s, x, 140, 368, 76, fill=WHITE, line=LINE2, lw=1.0)
        write(s, x + 20, 148, 90, 48, n, size=36, color=SCHOOL, bold=True, font=MONO)
        write(s, x + 108, 166, 240, 20, d, size=11, color=INK, bold=True)

    groups = [
        ('采集与精度', '7 项', 'M1 M3 M4 M5 M9 M10 M11', '5 ms 周期 · 端点误差 ≤2%', '必达 7 · 目标 0'),
        ('滤波与死区', '3 项', 'M6 M7 M8', '群延迟 ≤7 ms · 静置 σ ≤0.5 码', '必达 2 · 目标 1'),
        ('输出与链路', '10 项', 'M2 M12—M19 M26', 'P50 ≤15 ms · 丢包 ≤0.5%', '必达 9 · 目标 1'),
        ('交互与移动端', '2 项', 'M20 M32', '刷新 ≥60 fps · 连接 ≤5 s', '必达 1 · 目标 1'),
        ('校准与诊断', '4 项', 'M22—M25', '校准 ≤30 s · 漂移 2% 报警', '必达 2 · 目标 2'),
        ('配置与存储', '2 项', 'M21 M33', '4 套配置 · 写入 ≤50 ms', '必达 1 · 目标 1'),
        ('电源与整机', '5 项', 'M27—M31', '续航 ≥8 h · 功耗 ≤1.5 W', '必达 4 · 目标 1'),
    ]
    for i, (name, cnt, ids, eg, split) in enumerate(groups):
        x = 64 + (i % 4) * 292
        y = 240 + (i // 4) * 156
        card(s, x, y, 276, 140)
        write(s, x + 20, y + 16, 180, 22, name, size=12.5, color=INK, bold=True)
        write(s, x + 190, y + 16, 66, 20, cnt, size=11, color=SCHOOL, bold=True,
              font=MONO, align=PP_ALIGN.RIGHT)
        dither_bar(s, x + 20, y + 44, 236, 2, cell=2, color=LINE2)
        write(s, x + 20, y + 54, 236, 16, ids, size=7.5, color=MUTED, font=MONO, spc=0.6)
        write(s, x + 20, y + 78, 236, 40, eg, size=9.3, color=INK2, lh=1.6)
        write(s, x + 20, y + 114, 236, 16, split, size=8, color=MUTED, font=MONO, spc=0.4)

    write(s, 64, 568, 1152, 44,
          '口径：必达按实测最差情况判定，目标值留 20%—30% 裕量；每项都标注对应的任务书条目与测量方法，调值必须留痕。',
          size=10.5, color=SCHOOL_D, bold=True, lh=1.6)
    footer(s, 15)


# ============================================================ 16 延迟预算
def s16():
    s = new_slide()
    header(s, '03 / PROOF · LATENCY BUDGET', '15 ms 是分配出来的，不是估出来的', 'P.16')
    write(s, 64, 140, 660, 20, '端到端延迟预算（不含界面渲染）', size=10, color=SCHOOL,
          bold=True, font=MONO, spc=1.6)
    bars = [('采样等待', 2.5, 2.5, '200 Hz 周期 5 ms，平均等待半个周期'),
            ('滤波群延迟', 7.0, 7.0, '3 点平均 + 一阶低通，阶跃 50% 处约 7 ms'),
            ('组帧与提交', 0.3, 0.3, '16 B 帧，内存拷贝与 UDP 提交'),
            ('Wi-Fi 空口', 4.0, 5.0, '同房间直连，关省电、固定信道'),
            ('上位机解析', 0.3, 0.3, '收包到时间戳入队')]
    scale = 34.0  # px per ms
    for i, (name, lo, hi, note) in enumerate(bars):
        y = 172 + i * 66
        write(s, 64, y + 4, 108, 20, name, size=10.5, color=INK, bold=True)
        rect(s, 182, y, lo * scale, 24, fill=SCHOOL)
        if hi > lo:
            rect(s, 182 + lo * scale, y, (hi - lo) * scale, 24, fill=SCHOOL_T, line=SCHOOL, lw=0.75)
        lab = ('%.1f' % lo) if hi == lo else ('%.0f—%.0f' % (lo, hi))
        write(s, 182 + hi * scale + 10, y + 2, 90, 20, lab + ' ms', size=10, color=SCHOOL_D,
              bold=True, font=MONO)
        write(s, 182, y + 30, 520, 18, note, size=8.5, color=MUTED)

    rect(s, 64, 508, 660, 2, fill=LINE2)
    write(s, 64, 520, 120, 20, '合计', size=10.5, color=INK, bold=True)
    write(s, 182, 516, 300, 26, '13.1 — 15.1 ms', size=17, color=INK, bold=True, font=MONO)
    write(s, 420, 524, 320, 18, '与 M12 的 P50 ≤15 ms 一致', size=9, color=MUTED)

    rect(s, 64, 560, 660, 2, fill=LINE2)
    write(s, 64, 572, 660, 20, '对照：任务书底线与本课题目标', size=9.5, color=SCHOOL, bold=True,
          font=MONO, spc=1.4)
    cmp_rows = [('任务书底线', 'P50 ≤20 ms', 'P95 ≤30 ms', '单帧 ≤50 ms'),
                ('本课题目标', 'P50 ≤15 ms', 'P95 ≤22 ms', '单帧 ≤35 ms')]
    for i, (k, a, b, c) in enumerate(cmp_rows):
        y = 598 + i * 30
        write(s, 64, y, 130, 20, k, size=9.5, color=INK, bold=True)
        write(s, 200, y, 150, 20, a, size=10, color=(SCHOOL if i else MUTED), font=MONO,
              bold=bool(i))
        write(s, 356, y, 150, 20, b, size=10, color=(SCHOOL if i else MUTED), font=MONO,
              bold=bool(i))
        write(s, 512, y, 150, 20, c, size=10, color=(SCHOOL if i else MUTED), font=MONO,
              bold=bool(i))

    kpis = [('P50', '≤15', 'ms', '中位延迟'), ('P95', '≤22', 'ms', '尾部延迟'),
            ('MAX', '≤35', 'ms', '单帧最差'), ('SD', '≤4', 'ms', '抖动标准差')]
    for i, (k, v, u, d) in enumerate(kpis):
        x = 760 + (i % 2) * 232
        y = 156 + (i // 2) * 152
        card(s, x, y, 216, 132)
        write(s, x + 20, y + 16, 120, 16, k, size=9, color=MUTED, bold=True, font=MONO, spc=1.6)
        write(s, x + 20, y + 38, 120, 42, v, size=32, color=SCHOOL, bold=True, font=MONO)
        write(s, x + 118, y + 60, 40, 18, u, size=10, color=MUTED, font=MONO)
        write(s, x + 20, y + 96, 180, 18, d, size=9.5, color=INK2)

    rect(s, 760, 468, 448, 96, fill=SCHOOL_T, line=SCHOOL, lw=1.0)
    write(s, 780, 480, 408, 18, '若 P95 超过 22 ms', size=10.5, color=SCHOOL_D, bold=True)
    write(s, 780, 502, 408, 54, '优先压缩滤波（改 2 点平均）与空口（缩短帧长），不提高上报频率——提频只会放大抖动。',
          size=9.5, color=INK2, lh=1.6)
    footer(s, 16)


# ============================================================ 17 测试口径
def s17():
    s = new_slide()
    header(s, '03 / PROOF · TEST PROTOCOL', '先定口径，再谈达标', 'P.17')
    write(s, 64, 140, 500, 16, '测试条件（写死，任何人复测同一量级）', size=9.5, color=SCHOOL,
          bold=True, font=MONO, spc=1.4)
    conds = [('距离', '5 m 同房间、无隔墙', '对应 M14 丢包与延迟工况'),
             ('信道', '固定 1 / 6 / 11 之一', '关闭自动选信道，避免跳信道抖动'),
             ('校时', '往返校准偏差 ≤1 ms', '单向延迟测量的前提'),
             ('环境', '常温 20—26 ℃、连续 1 h', '用于 M24 漂移误报统计'),
             ('时长', '丢包统计 10 min', '任务书要求 5 min，本课题加倍'),
             ]
    for i, (k, v, d) in enumerate(conds):
        y = 170 + i * 74
        rect(s, 64, y, 3, 60, fill=SCHOOL)
        write(s, 80, y, 60, 18, k, size=9, color=MUTED, bold=True, font=MONO, spc=1.4)
        write(s, 140, y - 3, 300, 22, v, size=12, color=INK, bold=True)
        write(s, 140, y + 24, 300, 32, d, size=9, color=MUTED, lh=1.5)

    write(s, 500, 140, 500, 16, '判定规则', size=9.5, color=SCHOOL, bold=True, font=MONO, spc=1.4)
    rules = [('测一次取三次中位值', '凡单次测量的指标，均取三次独立测试的中位值，避免偶然值'),
             ('必达按最差情况判', '必达项以实测最差情况判定；目标项用于说明设计裕量'),
             ('每项标注任务书条目', '指标表三项对齐：编号—任务书依据—测量方法，缺一不可')]
    for i, (h, d) in enumerate(rules):
        y = 170 + i * 122
        rect(s, 500, y, 356, 106, fill=WHITE, line=LINE2, lw=1.0)
        write(s, 518, y + 14, 320, 20, h, size=11, color=INK, bold=True)
        write(s, 518, y + 42, 320, 52, d, size=9.3, color=INK2, lh=1.6)

    write(s, 880, 140, 340, 16, '证据链', size=9.5, color=SCHOOL, bold=True, font=MONO, spc=1.4)
    rect(s, 880, 170, 336, 146, fill=INK)
    write(s, 900, 184, 300, 18, '命名规则', size=8.5, color=SCHOOL_T, bold=True, font=MONO, spc=2)
    write(s, 900, 206, 300, 24, '日期—工况—指标编号', size=12, color=WHITE, bold=True)
    write(s, 900, 240, 300, 24, '20261205-5m-M12.csv', size=11, color=SCHOOL_T, font=MONO)
    write(s, 900, 272, 300, 34, '报告中的每个数值都能回到原始记录', size=9, color=WHITE, lh=1.5)

    rect(s, 64, 552, 1152, 60, fill=SCHOOL_T, line=SCHOOL, lw=1.0)
    rect(s, 64, 552, 6, 60, fill=SCHOOL)
    write(s, 88, 564, 1104, 40,
          '延迟定义：摇杆动作发生 → 上位机收到该帧并可用于显示，不含界面渲染；渲染另计 8—16 ms，不计入指标。',
          size=11.5, color=SCHOOL_D, bold=True, lh=1.5)
    footer(s, 17)


# ============================================================ 18 交付物
def s18():
    s = new_slide()
    header(s, '03 / PROOF · DELIVERABLES', '六件交付物，缺一件都不能验收', 'P.18')
    items = [
        ('01', '终端样机 1 套', '面包板免焊接装配，三只摇杆 + 三键 + OLED，上电即工作'),
        ('02', '固件源码', '采样 / 处理 / 通信 / 显示四任务，版本带日期与提交号'),
        ('03', '上位机程序', 'Qt 6 界面：坐标十字、实时曲线、参数面板、CSV 记录'),
        ('04', '移动端程序', 'Qt for Android，参数下发与分步校准引导'),
        ('05', '四套配置档案', '终端 NVS + 本地 JSON + OneNET 三处，掉电不丢'),
        ('06', '测试数据与报告', '延迟、丢包、重连、校准、续航记录 + 指标实测与误差分析'),
    ]
    for i, (no, h, d) in enumerate(items):
        x = 64 + (i % 3) * 392
        y = 148 + (i // 3) * 206
        card(s, x, y, 368, 182)
        write(s, x + 24, y + 18, 60, 20, no, size=11, color=SCHOOL, bold=True, font=MONO, spc=1.6)
        write(s, x + 24, y + 44, 320, 26, h, size=15, color=INK, bold=True)
        dither_bar(s, x + 24, y + 80, 40, 3, cell=3, color=SCHOOL)
        write(s, x + 24, y + 96, 320, 70, d, size=10.5, color=INK2, lh=1.7)

    rect(s, 64, 584, 1152, 48, fill=INK)
    write(s, 88, 596, 1100, 24,
          '验收一句话：样机能跑、指标能测、数据能查、结论能复现——四件事同时成立，课题即成立。',
          size=11.5, color=WHITE, bold=True)
    footer(s, 18)


# ============================================================ 19 结论
def s19():
    s = new_slide()
    header(s, '04 / CONCLUSION', '结论：可行，建议立项', 'P.19')
    concl = [('值得做', '三类方案均有空位，本题补的是口径与诊断。'),
             ('做得到', '单芯片闭环、器件到货、四周可排，难点在联调而非模块。'),
             ('可证明', '33 项指标可测、口径统一、数据可归档，结论可复现。')]
    for i, (h, d) in enumerate(concl):
        x = 64 + i * 392
        rect(s, x, 148, 368, 118, fill=WHITE, line=INK, lw=1.25)
        write(s, x + 22, 164, 40, 24, '0%d' % (i + 1), size=10, color=SCHOOL, bold=True,
              font=MONO, spc=1.2)
        write(s, x + 22, 186, 320, 26, h, size=16, color=INK, bold=True)
        write(s, x + 22, 216, 324, 46, d, size=10, color=INK2, lh=1.55)

    rect(s, 64, 290, 1152, 96, fill=SCHOOL)
    write(s, 88, 304, 400, 18, '立 项 建 议', size=9, color=SCHOOL_T, bold=True,
          font=MONO, spc=2.4)
    write(s, 88, 326, 1104, 48,
          '建议同意开题：按 M1—M33 组织设计与验收，测试数据当日归档；第三周末按预案做一次兜底决策。',
          size=14, color=WHITE, bold=True, lh=1.5)

    write(s, 64, 410, 400, 16, '下一步（前三周的执行顺序）', size=9.5, color=SCHOOL,
          bold=True, font=MONO, spc=1.4)
    steps = [('W1', '接线与采通', 'ADC 五路、按键三路、OLED 跑通，冻结采样与死区实测值'),
             ('W2', '处理与输出', '滤波、死区、映射、帧协议与 USB HID 跑通，参数冻结'),
             ('W3', '联调与判定', '链路、上位机、移动端联调；按预案决定是否切换备用路径')]
    for i, (w_, h, d) in enumerate(steps):
        x = 64 + i * 392
        rect(s, x, 438, 368, 104, fill=PAPER, line=LINE2, lw=1.0)
        write(s, x + 18, 450, 50, 20, w_, size=10, color=SCHOOL, bold=True, font=MONO, spc=1.4)
        write(s, x + 18, 472, 320, 20, h, size=12, color=INK, bold=True)
        write(s, x + 18, 494, 326, 36, d, size=9.3, color=INK2, lh=1.5)

    write(s, 64, 562, 1152, 50,
          '最后一句：可行不是因为乐观，而是因为每一项都能被测量——指标立得住，工作量与工期才立得住。',
          size=12.5, color=INK, bold=True, lh=1.6)
    footer(s, 19)


# ============================================================ 20 结束
def s20():
    s = new_slide('section')
    rect(s, 916, 96, 264, 264, fill=SCHOOL_D)
    pic(s, 'ic_joystick_2.png', 976, 156, h=144)
    rect(s, 56, 88, 80, 80, fill=WHITE, line=SCHOOL, lw=1.0)
    pic(s, 'logo_school.png', 64, 96, h=64)
    write(s, 64, 196, 700, 20, 'THANK YOU', size=10, color=SCHOOL, bold=True,
          font=MONO, spc=3)
    write(s, 64, 226, 780, 60, '谢谢聆听', size=44, color=WHITE, bold=True, spc=3)
    rect(s, 64, 302, 80, 4, fill=SCHOOL)
    write(s, 64, 326, 760, 24, '重庆科技大学 · 计算机科学与工程学院（人工智能学院）', size=12,
          color=GHOST)
    write(s, 64, 358, 760, 24, '无线体感游戏摇杆系统设计与实现 · 项目可行性报告', size=10.5,
          color=GHOST2, font=MONO)
    write(s, 64, 400, 760, 40,
          '可行不是因为乐观，而是因为每一项都能被测量。',
          size=13, color=WHITE, bold=True)
    rect(s, 64, 462, 560, 1, fill=SCHOOL)
    write(s, 64, 478, 760, 20, '33 METRICS · 7 GROUPS · 26 MUST-PASS · 4 WEEKS', size=9.5,
          color=RGBColor(0xC0, 0x5A, 0x9A), font=MONO, bold=True, spc=1.6)
    write(s, 64, 620, 760, 20, '李阳　2025520957　｜　指导教师　刘昶　王阳　｜　2026-12-15', size=10,
          color=GHOST2, font=MONO, spc=0.8)


# ------------------------------------------------------------ build
s01(); s02(); s03()
section('01', '为什么值得做', '必要性：需求真实存在，三类现有方案都留有空位——本题补的是口径与诊断。',
        ['体验缺口', '生态缺口', '验证缺口'], 4)
s05(); s06(); s07()
section('02', '凭什么做得成', '可行性：方案、条件、进度三条线同时成立；难点已在开工前逐个识别，并各自配有判据与兜底。',
        ['四层架构', '六个难点', '条件就位', '四周排期'], 8)
s09(); s10(); s11(); s12(); s13()
section('03', '怎么证明做成了', '可验收：33 项指标逐条可测，口径先定、数据可溯，达标与否不靠主观描述。',
        ['33 项指标', '延迟预算', '测试口径', '交付物'], 14)
s15(); s16(); s17(); s18()
s19(); s20()

out = os.path.join(r'd:\DWGC', '重庆科技大学-无线体感游戏摇杆系统-项目可行性报告-像素风.pptx')
prs.save(out)
print('saved', out, os.path.getsize(out) // 1024, 'KB', len(prs.slides._sldIdLst), 'slides')
