# -*- coding: utf-8 -*-
"""2026-12-12 巡检：把 12-11/12-12 的实测与问题补进两份 docx。"""
import copy, re, sys
import docx

ROOT = r"D:\DWGC"

def set_cell(cell, text):
    p = cell.paragraphs[0]
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r.text = ""
    else:
        p.add_run(text)
    for extra in cell.paragraphs[1:]:
        extra._element.getparent().remove(extra._element)

def append_row(table, values):
    tr = copy.deepcopy(table.rows[-1]._tr)
    table._tbl.append(tr)
    row = table.rows[-1]
    for c, v in zip(row.cells, values):
        set_cell(c, v)
    return row

def star_count(s):
    return s.count("★")

# ---------------------------------------------------------------- 数据记录
p1 = ROOT + r"\项目数据记录与理论对照.docx"
d = docx.Document(p1)

t5 = d.tables[4]
for v in [
    ("上报帧率（M2，v0.9.17）", "100 帧每秒 ±1%", "45 个 1 s 窗全部 100", "0", "达成；根因是发送相位写 tLastSend=now，每轮迟到全额累积"),
    ("按键响应（M11，v0.9.19）", "≤20 ms", "70 次：平均 6.94、P50 4.89、P95 9.64、max 10.11 ms", "余量约 2 倍", "达成；修前 max 26.1 ms，根因是 OLED 每 500 ms 整屏刷 1 KB"),
    ("端到端延迟（M12，1 m）", "P50≤15、P95≤22、max≤35 ms", "2.09 / 5.49 / 42.09 ms", "max 超 7.09 ms", "部分达成；三次有效轮中位"),
    ("延迟抖动（M13）", "σ≤4、峰峰≤20 ms", "2.28 / 41.07 ms", "峰峰超 21.07 ms", "部分达成；尖刺两形态：单点与 2—4 s 抬升"),
    ("5 m 丢包（M14，ch11）", "≤0.5%", "0.29 / 1.00 / 6.33%，中位 1.00%", "+0.50 个百分点", "未达成；6.33% 那轮丢包集中在第 9 分钟约 60 s 黑洞"),
    ("深睡电流（M28 增量项）", "未单设上限（量化书要求休眠 ≤50 mW）", "未实测（无 µA 表）；RTC 域上拉后两键约多 150 µA", "—", "待补；报告只能写“未实测、理论 0.15 mA 量级”"),
]:
    append_row(t5, v)

t6 = d.tables[5]
append_row(t6, ("DWGC_Joystick v0.9.24", "1,024,455 B", "78%", "90,992 B", "27%",
                "M14 对照开关 WIFI_LEGACY_ONLY=1 只跑 11b/g；横幅与 OLED 版本号补齐到 v0.9.24"))

t7 = d.tables[6]
for v in [
    ("M2 上报率（12-12 复核）", "100 帧每秒 ±1%", "45 个 1 s 窗 tx 恒 100", "达成", r"_t\serial_m2_fps_20261212_1702.log"),
    ("M11 按键响应", "≤20 ms", "70 次 max 10.11 ms，>20 ms 零次", "达成", r"_t\serial_m11_key_20261212_1719.log"),
    ("M12 延迟", "P50≤15 / P95≤22 / max≤35 ms", "P50 2.09 / P95 5.49 / max 42.09 ms", "P50、P95 达成；max 未达", r"_t\serial_1m_rtt_20261212_1545/1601/1611.log"),
    ("M13 抖动", "σ≤4 / 峰峰≤20 ms", "σ 2.28 / 峰峰 41.07 ms", "σ 达成；峰峰未达", "同上三份日志"),
    ("M14 丢包", "≤0.5%（5 m、600 s）", "0.29 / 1.00 / 6.33%，中位 1.00%", "未达成", r"_t\20261211-5m-M14_run21/22/23_summary.txt"),
    ("M28 深度休眠与唤醒", "15 min 静置进睡、按键唤醒", "自动进睡 900 s 已触发；o 后 83 s 无枚举；A 键唤醒后标定不丢", "进睡与唤醒达成；功耗未实测", r"_t\serial_t3_final_20261212.log、_t\serial_t3_sleep_20261212.log"),
]:
    append_row(t7, v)

t8 = d.tables[7]
for v in [
    (r"_t\serial_m2_fps_20261212_1702.log", "12-12 17:02 M2 帧率，45 个 1 s 窗，# hz 的 tx 恒 100", "45 窗"),
    (r"_t\serial_m11_key_20261212_1719.log", "12-12 17:19 M11 按键设备侧打点，70 次", "70 次"),
    (r"_t\serial_1m_rtt_20261212_1545.log 等三份", "12-12 1 m、ch11、5 min 静置的 RTT 三次有效轮", "—"),
    (r"_t\serial_t3_final_20261212.log", "12-12 18:48 待机自动进睡 + 睡后秒醒缺陷的证据", "—"),
    (r"_t\serial_t3_sleep_20261212.log", "12-12 18:58 o 命令进睡，83 s 无设备枚举，A 键唤醒", "—"),
    (r"_t\rtt_1m_20261212_1611.png", "12-12 末轮延迟分布图", "—"),
]:
    append_row(t8, v)

d.save(p1)
print("数据记录：表5 +6 行、表6 +1 行、表7 +6 行、表8 +6 行")

# ---------------------------------------------------------------- 问题记录
p2 = ROOT + r"\项目问题与解决记录.docx"
d2 = docx.Document(p2)
t1 = d2.tables[0]

new_items = [
    ("★★★★★", "待机 15 min 永不触发（M28 前置）",
     "现象：静置 18 分钟零 # idle 事件。根因两层：零点漂 25 个码值（≈1.25% 满量程）越过 ACTIVITY_MIN=16；扳机通路本身慢漂（raw 两分钟 1656→1831→1886 mV），扳机无死区遮挡，单路就足以打死待机",
     "z 重取中位（新 zero 1652/1653/1678/1636/1666）；ACTIVITY_MIN 16→60（v0.9.20）；新增 ACTIVITY_MIN_TRIG 300（v0.9.21）；动作需连续 3 拍（15 ms）超阈值（v0.9.22）",
     "收益：18:48:21 自动进睡，距最后动作 900 s，判定口径可用。代价：阈值抬高后轻推 60 码值以内不再算动作，需在报告写明“唤醒需明显动作”",
     r"_t\serial_t3_idle_20261212.log、_t\serial_t3_final_20261212.log"),
    ("★★★★★", "深睡后 1 秒即被唤醒（M28 进阶）",
     "现象：18:48:21 进睡、18:48:22 端口就回来。根因：S3 深睡关闭数字域内部上拉，纯 INPUT_PULLUP 的按键悬空变低，EXT1 的 ANY_LOW 直接误判按下",
     "抽出 doDeepSleep() 统一入口（自动关机与串口 o 共用），睡前用 rtc_gpio_pullup_en() / rtc_gpio_pulldown_dis() 把 A(18)/B(21) 上拉切进 RTC 域（v0.9.23）",
     "收益：o 后 83 s 无任何设备枚举，A 键唤醒成功且标定不丢。代价：RTC 域上拉约 45 kΩ，两路多约 150 µA 静态电流，量化书“休眠 ≤50 mW”仍有余量但需注明",
     r"_t\serial_t3_sleep_20261212.log、v0.9.23 改动见 docs\代码变更记录.md"),
    ("★★★★★", "上报帧率只有 94.56（M2）",
     "现象：实测 94.56 帧每秒，收包率却 99.89%，排除丢包。根因：发送时刻写成 tLastSend = now，主循环每轮固定迟到 0.5—1 ms，误差逐轮全额累积",
     "改 tLastSend += sendPeriod，落后超过 4 个周期才重锚（v0.9.17）",
     "收益：45 个 1 s 窗 tx 恒 100，M2 达成。代价：重锚阈值引入 40 ms 内的相位跳变，日志里可见但不成串",
     r"_t\serial_m2_fps_20261212_1702.log"),
    ("★★★★", "按键响应 max 26.1 ms，2 次超 20 ms（M11 不达标）",
     "现象：平均 5.4 ms 正常，长尾却到 26.1 ms。根因：OLED 每 500 ms 整屏刷 1 KB，400 kHz I2C 约 25 ms，整段阻塞主循环",
     "v0.9.19 把 oledDraw() 搬到 core 0 低优先级任务（xTaskCreatePinnedToCore），I2C 只有 OLED 一个设备，无需加锁",
     "收益：70 次复测 max 10.11 ms、>20 ms 零次，M11 达成、余量约 2 倍。代价：OLED 刷新与主循环并发，极端情况下显示落后一帧",
     r"_t\serial_m11_key_20261212_1719.log；对照 _t\serial_m3_key_20261212_1703.log"),
    ("★★★★", "5 m 丢包 1.00%，距 0.5% 差一步（M14）",
     "现象：12-11 三轮 0.29 / 1.00 / 6.33%，中位 1.00%；长尾是成串丢包（6.33% 那轮第 9 分钟约 60 s 黑洞，丢约 2,300 包）。怀疑 11n 的 A-MPDU 一次校验失败连带补发",
     "新增 WIFI_LEGACY_ONLY 与 applyWifiProtocol()，AP 只跑 11b/g；配 tools\run_m14_3rounds.ps1 三轮对照（均已就绪，未烧录未实跑）",
     "收益：拿到“关 11n 是否压住长尾”的对照证据。代价：11g 上限 54 Mbps，若保留须在报告写明理由",
     r"_t\20261211-5m-M14_run21/22/23_summary.txt"),
    ("★★★", "串口横幅与 OLED 版本号停在 v0.9.19",
     "现象：v0.9.20—v0.9.23 只改日志文案没升版，靠横幅判断板上跑哪一版一直不可靠，两次实测因此白跑",
     "v0.9.24 把 Serial 横幅与 OLED 两处版本号统一补齐，并在横幅加一行 # wifi: legacy_only=? set_protocol=?",
     "收益：板上版本与协议配置一眼可查。代价：每次改行为都必须同步三处版本号，忘了就又漂",
     "v0.9.24 编译回执；docs\代码变更记录.md 12-12 夜节"),
]

# 读出现有行（跳过表头），按星级稳定排序后重写
rows = []
for r in list(t1.rows)[1:]:
    cells = [c.text for c in r.cells]
    rows.append((star_count(cells[0]), cells))

for stars, name, phen, fix, gain, ev in new_items:
    rows.append((star_count(stars), [stars, name, phen, fix, gain, ev]))

rows.sort(key=lambda x: -x[0])          # 稳定排序，同星级保持原序

# 先补足行数（深拷贝模板行）
while len(t1.rows) - 1 < len(rows):
    tr = copy.deepcopy(t1.rows[-1]._tr)
    t1._tbl.append(tr)

for idx, (stars, cells) in enumerate(rows):
    row = t1.rows[idx + 1]
    cells[0] = "%d　%s" % (idx + 1, "★" * stars)
    for c, v in zip(row.cells, cells):
        set_cell(c, v)

t2 = d2.tables[1]
for v in [
    ("N15", "5 m 丢包仍差 0.5%（中位 1.00%）", "判据 ≤0.5%（5 m、600 s、ch11）",
     "v0.9.24 只跑 11b/g 后三轮中位 ≤0.5%；仍不过则按“最优 0.13%、典型 0.2—0.3%、偶发干扰轮次超限”如实写", "M14"),
    ("N16", "深睡电流未实测", "量化书要求休眠 ≤50 mW，无 µA 表",
     "借 µA 表或用 USB 电流计测 15 min 均值；测不到则报告写“未实测 + 理论 0.15 mA 量级”", "M28、M29"),
    ("N17", "第一组软指标（M3/M4/M5/M18/M19/M20）未实跑", "采集包 tools\m_soft_batch.bat 与上位机 v0.5、收包脚本 v0.5 已就绪",
     "serial 段与 udp 段各跑一次，六项都有数值与判定落 _t\m_soft_*.txt", "M3/M4/M5/M18/M19/M20"),
    ("N18", "M17 断线回中在 PC 侧不可观测", "断线期间没有帧到达 PC，收包侧拿不到证据",
     "Windows 游戏控制器属性面板人眼验证 + 截图存档；或固件侧另加串口打印", "M17"),
    ("N19", "M21/M22/M24 三处口径与实现对不上", "M21 要 4 套档案但固件只有 cfgA/cfgB 双槽；M22 要 ≤30 s 但现流程 90 s；M24 实现阈值 60 mV≈4.1% 而量化书要 >2% 报警",
     "改实现或改报告口径，需拍板；拍板前不得在报告里写“已达成”", "M21、M22、M24"),
]:
    append_row(t2, v)

t3 = d2.tables[2]
for v in [
    (r"tools\m_soft_batch.ps1、.bat", "12-12 新增：M3/M4/M5/M18/M19/M20 一个入口，serial 段采串口、udp 段收音包与重绘率"),
    (r"tools\run_m14_3rounds.ps1、.bat", "12-12 新增：M14 三轮对照，独立子进程调用 run_5m_loss_test.ps1，取有效轮中位判 0.5%"),
    (r"_t\m_soft_serial_20261212_1943.txt", "软指标采集包无串口时的空跑回执，验证脚本能干净退出"),
]:
    append_row(t3, v)

d2.save(p2)
print("问题记录：表1 重排为 %d 行（新增 6 条）、表2 +5 行、表3 +3 行" % len(rows))
