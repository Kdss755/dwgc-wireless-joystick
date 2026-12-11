import docx

SRC = r"D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx"

REPL = [
    ("兼作链路质量统计；当前固件未实现，M18 达标前须补齐",
     "兼作链路质量统计；v0.9 已实现 0xA6 心跳与 0xA7 ack"),
    ("最坏 1.4 s，满足 ≤2 s 指标", "最坏 1.4 s，满足 ≤2.5 s（M16）"),
    ("中位 ±205 码，约 ±0.17 V；固件默认 120 mV（±148 码，约 3.6%）",
     "中位 ±205 码（5%，验收值）；固件当前默认 120 mV（±148 码，3.6%），M6 验收前调到 5%"),
    ("低电量检测用两只 1 kΩ 电阻串联分压、中点接 GPIO5（ADC1_CH4），1:1 比例由固件乘 2 还原，阈值 4.6 V 用于提示适配器或线缆异常；本项目无电池，掉电前不做续航告警。",
     "低电量检测用两只 1 kΩ 电阻做 1:1 分压，中点接 GPIO5（ADC1_CH4），固件按 2 倍还原。现接法上端接 3V3 轨，判 3V3 低于 2.9 V 为供电异常，可测断电与跌落，但不能折算剩余电量；若要做 4.6 V 级提前告警，需改 100 kΩ／20 kΩ 直取 5 V 排针（见 M27）。本项目无电池，掉电前不做续航告警。"),
]


def iter_paragraphs(document):
    for p in document.paragraphs:
        yield p
    for tb in document.tables:
        for r in tb.rows:
            for c in r.cells:
                for p in c.paragraphs:
                    yield p


d = docx.Document(SRC)
miss = 0
for p in iter_paragraphs(d):
    full = p.text
    if not full:
        continue
    for old, new in REPL:
        if old not in full:
            continue
        done = False
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                done = True
                break
        if done:
            continue
        merged = p.text.replace(old, new)
        if p.runs:
            p.runs[0].text = merged
            for r in p.runs[1:]:
                r.text = ""
for old, _ in REPL:
    print(("已改 " if any(old in p.text for p in d.paragraphs) else "") + old[:14])
d.save(SRC)
print("saved")
