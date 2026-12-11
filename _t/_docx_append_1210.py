# -*- coding: utf-8 -*-
"""往《项目问题与解决记录》表 0 追加 12-10 的 6 条，并按★降序重排 + 重新编号。
只动表格行文本，其余格式靠“深拷贝同星级行”继承。
"""
import copy
import re
from docx import Document

DOC = r"D:\DWGC\项目问题与解决记录.docx"

NEW = [
    # (星级, 问题, 现象与根因, 解决动作, 收益与代价, 证据位置)
    (4,
     "OLED 上五个轴恒为 0，串口 CSV 却一直有数",
     "现象：推杆、推扳机，屏上 X/Y/X2/Y2/T 全是 0；同一时刻抓的 CSV 五轴正常（最大 1994）。"
     "根因：oledDraw() 打印的是 pkt.x/pkt.y/pkt.trig，而 pkt 是断链回中后的对外报文——"
     "裸板没有客户端时 g_linkLost=1，五个轴被强制置 0。12-08 已把串口 CSV 改成打 s.x，"
     "OLED 这一处漏了，同一个坑踩第二次。",
     "v0.9.9 改为直接读环形缓冲里最新一帧原始值 g_ring[(g_wr-1)&(RING_CAP-1)]，"
     "一处改动覆盖屏显示；同时把边界写进注释：断线回中只作用于对外输出，本地显示看真实值。",
     "收益：本地显示终于反映真实输入，裸板调试不再被假 0 误导。"
     "代价：断链瞬间屏上数值与 UDP/HID 输出不一致，这是刻意的。",
     "DWGC_Joystick.ino oledDraw()；项目状态 12-10 条"),
    (4,
     "扳机翻转符号后推到底提前饱和，另一侧永远到不了满偏",
     "现象：TRIGGER_INVERT 置 1 后，推到底数值提前顶到 ±1000，反向行程用不满。"
     "根因：js_trigger_out() 用“翻转之后的 d 的符号”去挑 span_neg / span_pos。"
     "而两侧物理行程本就不对称（中位 1666 mV → 下 20 用掉 1646 mV、上 3135 只有 1469 mV），"
     "翻转后等于拿 1469 当“往下推”的满行程，t 冲到 1.12 被截断。",
     "v0.9.11 改为按电压相对中位的物理方向选跨度（raw = mv - center），翻转只作用于最终符号；"
     "另加串口 t 现场翻转方向，试错不必重烧。",
     "收益：两侧都能走到满偏，行程不再白丢 11%。"
     "代价：跨度选择与符号解耦后，“翻转”不再改归一化基准，理解成本略高，已在注释写明。",
     "joystick_core.c js_trigger_out()；config.h TRIGGER_INVERT"),
    (4,
     "无操作待机（M28）永远进不去，g_idleEn 改成 1 也没用",
     "现象：静置数分钟屏不灭、数据流不停，从不打印 # idle: standby。"
     "根因：活动判据是“任一轴非 0 即算有人在用”，而扳机静止残差实测 −8（中位偏移约 37 mV，"
     "越过 25 mV 死区），采样回调每 5 ms 刷新一次无操作计时，30 s 阈值永远到不了。"
     "注意：先按“总开关被关”排查过一轮，方向是错的。",
     "v0.9.14 把判据改为“幅值 ≥ ACTIVITY_MIN=16 计数”（摇杆 0.8%、扳机 1.6% 满量程）；"
     "同时用 z 重取中位把残差清到 0。",
     "收益：复位后静置 30 s 实测触发待机，屏与数据流同步停。"
     "代价：阈值取太大会漏掉轻微操作，16 是按实测噪声定的；换器件后要重核。",
     "项目状态 12-10 条；config.h ACTIVITY_MIN"),
    (3,
     "模块电源脱开后标定，会把 ADC 悬空满值 3135 mV 当中位写进 NVS",
     "现象：接线前后各按了一次 z，中位被写成 L/R/T 全 3135 mV 并落盘 # nvs: saved cfgA seq=5，"
     "若此时重启则整机标定全废。根因：3V3/GND 脱开后五路模拟输入悬空，ADC 读到上限；"
     "同一时刻 VBAT 仍正常 1628 mV，可据此排除 ADC 故障。固件当时对中位没有任何合理性判断。",
     "v0.9.15 加三重校验：读槽、写前、c/z 赋值前都过同一套判据（中位 0.2—2.95 V、"
     "扳机行程 ≥50 mV、死区 10—400 mV）；坏槽自动回落到另一份。另加串口 v 回读六路原始 mV。",
     "收益：一次误操作不再可能把两份槽都写坏。代价：中位合法的极端接法（外接分压到边界）会被误拒，需改判据。",
     "DWGC_Joystick.ino calSane()/centersOk()；接线表「排查口诀 2」"),
    (3,
     "UDP 丢包率一度算成 16.31%，但这个数不能当空口丢包率",
     "现象：同一链路三轮测得 59.28% / 35.40% / 16.31%，波动大且与直觉不符。"
     "根因（对 35,043 帧逐帧复核）：接收端不是实时收包而是攒批吐（73.2% 相邻帧 <0.5 ms，"
     "只有 2.0% 落在正常 100 Hz 节奏）；22.1% 的“丢包”发生在同一毫秒内的 seq 跳变（收端队列溢出）；"
     "6 次 2 s 级静默里 4 次是设备压根没发（seq 只前进 4—15）。",
     "udp_recv.py 升 v0.4：perf_counter 单调时钟 + t_mono_ms 列、SO_RCVBUF 2 MB、收发线程分离、"
     "丢包归因分“同毫秒跳变 / 真断流”；link_test.ps1 修掉变量定义顺序 bug"
     "（$netsh 等在 14 行先用，PowerShell 报 BadExpression），并新增逐 10 s RSSI 落盘。"
     "修完 1 m 复跑得 1.24%。",
     "收益：指标从“测不准”变成“可归因”，1 m 的 1.24% 有逐帧证据。"
     "代价：多一列 t_mono_ms，旧脚本按 10 列解析会错位。",
     "docs/UDP首轮完整数据复核.md；_t/udp_1m.csv"),
    (2,
     "串口单字符命令会被开端口时的杂散字节误触发",
     "现象：待机实测反复失败，最后查出 # idle: off——待机总开关被切成关，而没人主动按过 s。"
     "根因：指令集是单字符即时执行（c/r/m/q/w/p/s/t/z/v），上位机打开端口瞬间的杂散字节会被当成命令；"
     "其中 m（输出模式）、s（待机）、t（扳机方向）都是切换型，误触即改变行为。",
     "短期：把关键状态全部回读到启动横幅（idle=、tinv=、axinv=），排查先看横幅；"
     "确认被误切时按一次 s 恢复或复位回默认。命令改为“需回车确认”列入待办。",
     "收益：同类“功能莫名失效”能在一行横幅里排除。代价：横幅变长；根因（单字符即时执行）仍在。",
     "串口日志 # idle: off / # idle: on"),
]


def cell_set_text(cell, text):
    """保留第一个段落与第一个 run 的格式，替换文字。"""
    paras = cell.paragraphs
    p = paras[0]
    for extra in paras[1:]:
        extra._element.getparent().remove(extra._element)
    runs = p.runs
    if not runs:
        r = p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r._element.getparent().remove(r._element)


def star_count(tr):
    txt = "".join(n.text or "" for n in tr.iter() if n.tag.endswith("}t"))
    return txt.count("★")


doc = Document(DOC)
tbl = doc.tables[0]
trs = list(tbl.rows)
header, data = trs[0]._tr, [r._tr for r in trs[1:]]

# 每星级挑一个模板行（拷贝它可继承字号/对齐/边框）
templates = {}
for tr in data:
    s = star_count(tr)
    templates.setdefault(s, tr)

# 生成新行
new_trs = []
for stars, *texts in NEW:
    tpl = templates.get(stars)
    if tpl is None:
        tpl = templates[max(templates)]
    tr = copy.deepcopy(tpl)
    # 用临时 Row 包装以便按列写文本
    from docx.table import _Row
    row = _Row(tr, tbl)
    for c, txt in zip(row.cells[1:], texts):   # 首列留给序号
        cell_set_text(c, txt)
    # 首列只放序号占位，稍后统一重编
    cell_set_text(row.cells[0], f"0\u3000{'★' * stars}")
    new_trs.append(tr)

# 按星级降序重排（同星级保持原序，新条目追加在同星级末尾）
groups = {}
for tr in data:
    groups.setdefault(star_count(tr), []).append(tr)
for tr in new_trs:
    groups.setdefault(star_count(tr), []).append(tr)

ordered = []
for s in sorted(groups, reverse=True):
    ordered.extend(groups[s])

# 重写表体（新行是拷贝出来的、还没进文档，只摘掉原有行）
for tr in data:
    tr.getparent().remove(tr)
for tr in ordered:
    tbl._tbl.append(tr)

# 统一重编号
from docx.table import _Row
for i, tr in enumerate(ordered, start=1):
    row = _Row(tr, tbl)
    s = star_count(tr)
    cell_set_text(row.cells[0], f"{i}\u3000{'★' * s}")

doc.save(DOC)
print("完成：数据行", len(ordered))
for i, tr in enumerate(ordered, start=1):
    row = _Row(tr, tbl)
    print(f"{i:>2}", row.cells[0].text.strip().replace("\u3000", " "), "|", row.cells[1].text.strip()[:40])
