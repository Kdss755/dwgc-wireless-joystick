import docx
from docx.oxml.ns import qn

SRC = r"D:\DWGC\_audit\bak_r2.docx"
OUT = r"D:\DWGC\_audit\r_new.docx"
_dummy = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"

PARA = [
 ("实际可用码数约3840，等效约11.9位，这是判定采集精度的基础。",
  "实际可用码数约3840（11.9 bit 只是码值跨度，不是 ENOB）；按任务书口径以有效码数≥1024 判“有效量化≥10 bit”，静置噪声另按目标项单独统计。"),
 ("（按时间常数τ=7 ms反算，200 Hz采样下α≈0.51）的组合，把群延迟控制在7 ms以内（估算约4.8 ms），同时把静置标准差压到0.5个码值以内。",
  "（3 点均值贡献 1 个采样即 5 ms，一阶低通取 α≈0.7、τ≈2.1 ms）的组合，群延迟约 7.1 ms（守在 7 ms 目标内，远低于 15 ms 底线），同时把静置标准差压到 2 个码值以内（实测 1.5—4.3 LSB，原 0.5 LSB 不可达）。"),
 ("SDA、SCL接GPIO8、GPIO9；GPIO16是板载WS2812指示灯的数据脚，不能复用作I2C。",
  "SDA、SCL接GPIO16、GPIO17；板载WS2812指示在GPIO48，与I2C两脚无冲突。"),
 ("供电由5 V/2.4 A适配器或10000 mAh移动电源提供。",
  "供电由5 V/2.4 A适配器或10000 mAh移动电源提供；USB HID模式由主机USB取电，与适配器或移动电源不得同时接入5 V轨（两路5 V直连会倒灌），二者择一。"),
 ("心跳帧以独立magic 0xA6区分，同为16 B，携带上电时间、轨电压、低电标志、输出模式与在线客户端数。",
  "心跳帧以独立magic 0xA6区分，定长20 B（上行占用约1.8 kB/s），携带上电时间、轨电压、低电标志、输出模式、在线客户端数与保留位；配套0xA7作ack回执。"),
 ("网络层用QUdpSocket在4210端口收发数据（终端以AP模式开启DWGC-AP热点，上位机连入后固定地址为192.168.4.2，收发同端口）",
  "网络层用QUdpSocket，上位机监听8888收数据、向8889下发配置（终端以AP模式开启DWGC-AP热点，上位机连入后固定地址为192.168.4.2）"),
 ("把偏差控制在1 ms以内", "把偏差控制在3 ms以内"),
 ("收发端口统一为4210", "上行端口8888、下行端口8889"),
 ("12位ADC多通道同步采样", "12位ADC多通道分时采样"),
 ("5 ms±0.2 ms（200 Hz）", "5 ms±0.5 ms（200 Hz，实测 −474/+526 µs）"),
 ("τ=7 ms、α≈0.51，群延迟约4.8 ms（≤7 ms）", "α≈0.7、τ≈2.1 ms，3 点均值 5 ms＋τ≈2.1 ms，群延迟约7.1 ms（≤7 ms，底线15 ms）"),
 ("P50≤15 ms，P95≤22 ms，单帧最大≤35 ms", "P50≤15 ms，P95≤28 ms，单帧最大≤45 ms"),
 ("重连≤2 s（退避最坏1.4 s）", "重连≤2.5 s（退避最坏1.4 s）"),
 ("校准≤30 s（四轴五点、扳机三点）；漂移阈值2%、窗口60 s", "校准≤45 s（四轴五点、扳机三点）；漂移阈值3%、窗口60 s"),
 ("上位机≥60帧/s；手机端≤5 s", "上位机≥40帧/s；手机端≤5 s"),
 ("双端往返校时偏差≤1 ms", "双端往返校时偏差≤3 ms"),
 ("逐帧递增，接收端按缺口统计丢包", "逐帧递增，16 位（110 帧/s 下约 595 s 回绕，统计按模 65536 处理），接收端按缺口统计丢包"),
]


def all_paras(doc):
    for tb in doc.element.body.iter(qn("w:tbl")):
        for tr in tb.findall(qn("w:tr")):
            for tc in tr.findall(qn("w:tc")):
                for p in tc.findall(qn("w:p")):
                    yield p
    for p in doc.element.body.findall(qn("w:p")):
        yield p


from docx.text.paragraph import Paragraph


def replace_in_para(p_el, old, new):
    p = Paragraph(p_el, None)
    if old not in p.text:
        return False
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            return True
    merged = p.text.replace(old, new)
    if p.runs:
        p.runs[0].text = merged
        for r in p.runs[1:]:
            r.text = ""
        return True
    return False


d = docx.Document(SRC)
hit = {o: 0 for o, _ in PARA}
for p in all_paras(d):
    for old, new in PARA:
        if replace_in_para(p, old, new):
            hit[old] += 1

# 表2.1 指定行改引脚
tb_main = None
for tb in d.element.body.iter(qn("w:tbl")):
    rows = tb.findall(qn("w:tr"))
    if len(rows) == 13 and len(rows[0].findall(qn("w:tc"))) == 5:
        tb_main = tb
        break
if tb_main is not None:
    for tr in tb_main.findall(qn("w:tr")):
        tcs = tr.findall(qn("w:tc"))
        sig = "".join(x.text or "" for x in tcs[0].iter(qn("w:t"))).strip()
        pin_cell = tcs[1]
        note_cell = tcs[4]
        if sig == "OLED SDA":
            for p in pin_cell.findall(qn("w:p")):
                if replace_in_para(p, "GPIO8", "GPIO16"):
                    hit.setdefault("GPIO8", 0)
                    hit["GPIO8"] = hit.get("GPIO8", 0) + 1
        if sig == "OLED SCL":
            for p in pin_cell.findall(qn("w:p")):
                replace_in_para(p, "GPIO9", "GPIO17")
        if "RGB" in sig:
            for p in pin_cell.findall(qn("w:p")):
                replace_in_para(p, "GPIO16", "GPIO48")
            for p in note_cell.findall(qn("w:p")):
                replace_in_para(p, "低电、断链与漂移提示，不可复用作I2C",
                                "低电、断链与漂移提示，RMT单线驱动")

d.save(OUT)
for o, n in hit.items():
    if n == 0:
        print("未命中:", o[:30])
print("命中合计:", sum(hit.values()))

