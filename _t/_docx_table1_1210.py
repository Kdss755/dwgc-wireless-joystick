# -*- coding: utf-8 -*-
"""表 1 未闭合事项收口 + 新增两条；抬头版本与记录周期改到 12-10。"""
import copy
from docx import Document
from docx.table import _Row

DOC = r"D:\DWGC\项目问题与解决记录.docx"


def cell_set_text(cell, text):
    paras = cell.paragraphs
    p = paras[0]
    for extra in paras[1:]:
        extra._element.getparent().remove(extra._element)
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r._element.getparent().remove(r._element)


doc = Document(DOC)

# —— 抬头 ——
for p in doc.paragraphs:
    if p.text.strip().startswith("记录周期："):
        cell_runs = p.runs
        cell_runs[0].text = "记录周期：2026 年 11 月 26 日 — 2026 年 12 月 10 日"
        for r in cell_runs[1:]:
            r._element.getparent().remove(r._element)
    elif p.text.strip().startswith("版本："):
        cell_runs = p.runs
        cell_runs[0].text = "版本：v1.3\u30002026 年 12 月 10 日"
        for r in cell_runs[1:]:
            r._element.getparent().remove(r._element)

t1 = doc.tables[1]

# —— 已收口的四项：事项前加标记，关闭条件换成 12-10 结论 ——
CLOSED = {
    "N1": "已关闭（12-10）：527 mV 是 12-04 接线未稳时读数。12-10 重标实测 center 1666 mV、"
          "下侧 1646 mV、上侧 1469 mV，满行程覆盖 20—3135 mV，M10 判据可用",
    "N3": "已关闭（12-10）：右摇杆、分压 12-08 接入；OLED 12-10 点亮并能刷新五轴"
          "（先前“恒 0”是显示取值 bug，非未接线）",
    "N5": "已关闭（12-10）：HID 已被 joy.cpl 识别为五轴 32 键手柄；OLED 正常显示；"
          "NVS 双槽 cfgA/cfgB + CRC 已实测掉电不丢",
    "N11": "已关闭（12-10）：第三轮标定按“每个方向都来、90 s”完成，"
           "LX 54..3135、LY 45..3135 mV，实测端点已写入 NVS",
    "N12": "已关闭（12-10）：udp_test.bat v0.5（CRLF、python 回退、ipconfig 自检、末尾 pause）"
           "跑通 16.31% 与 1.24% 两轮，0 包是本机当时未拿到 192.168.4.2",
}
for row in t1.rows[1:]:
    code = row.cells[0].text.strip()
    if code in CLOSED:
        cell_set_text(row.cells[1], "（已关闭）" + row.cells[1].text.strip())
        cell_set_text(row.cells[3], CLOSED[code])

# —— 两条判据更新 ——
for row in t1.rows[1:]:
    code = row.cells[0].text.strip()
    if code == "N4":
        cell_set_text(row.cells[2], "固件已是 SAMPLE_HZ 200、TELEMETRY_HZ 100；"
                                    "12-10 的 1 m 轮实测设备端 94.56 fps（6,599 帧 / 69.79 s）")
        cell_set_text(row.cells[3], "复核 94.56 fps 与 100 的差距：按 q 关掉 CSV 打印再跑一轮，"
                                    "对比设备侧 seq 增速；若确认是串口打印挤占主循环则记录为已知限制")
    elif code == "N9":
        cell_set_text(row.cells[2], "OLED、NVS 24 项、ack 链路判定（19 次超时全部 1 s 内恢复）、"
                                    "双模切换、30 s 待机均已于 12-10 上板验证；只剩深睡唤醒未做")

# —— 新增两条（复用末行格式）——
NEW_ROWS = [
    ("N13", "5 m 距离实测未做（M12—M14）", "1 m 已复跑：丢包 1.24%（6,517 帧 / 69.79 s，"
            "同毫秒跳变 40 + 真断流 42，stall=0）；5 m 缺卷尺/测距工具",
     "有测距工具后跑 tools/link_test_5m.bat；跑前先按 s 关掉待机，否则 30 s 不动就睡过去、"
     "数据流断在那一刻", "M12—M14"),
    ("N14", "15 min 深度休眠与按键唤醒未实测", "30 s 待机已于 12-10 实测触发（屏灭 + 数据流停），"
            "15 min 深睡与“拔 USB 后按 A 键唤醒”只做过代码审查",
     "拔掉 USB 供电（走 5 V 适配器）静置 15 min 确认进入深睡；再按 A/B 键验证 EXT1 唤醒，"
     "失败则依赖 RTC 兜底并记录", "M28、M29"),
]
last_tr = t1.rows[-1]._tr
for cells_text in NEW_ROWS:
    tr = copy.deepcopy(last_tr)
    t1._tbl.append(tr)
    row = _Row(tr, t1)
    for c, txt in zip(row.cells, cells_text):
        cell_set_text(c, txt)

doc.save(DOC)
print("表1 行数：", len(t1.rows))
for row in t1.rows:
    print(" | ".join(c.text.strip()[:34] for c in row.cells))
