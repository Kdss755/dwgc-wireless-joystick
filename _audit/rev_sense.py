# -*- coding: utf-8 -*-
"""对可行性报告做三类修订：补体感(MPU6050)、压缩堆积内容、修表格/行距/封面。"""
import copy, re
import docx
from docx.shared import Pt
from docx.enum.text import WD_LINE_SPACING
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

SRC = r"D:\DWGC\_backup\可行性报告_改体感加精简前_20261212.docx"
DST = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"

d = docx.Document(SRC)

# ---------- 收集段落（文档顺序，只计非空） ----------
paras = []
def walk(container):
    for child in container.iterchildren():
        tag = child.tag.split('}')[-1]
        if tag == 'p':
            p = Paragraph(child, d)
            if p.text.strip():
                paras.append(p)
        elif tag == 'tbl':
            t = Table(child, d)
            for r in t.rows:
                for c in r.cells:
                    walk(c._tc)
walk(d.element.body)
print('非空段落数:', len(paras))

def P(i):  # 1-based
    return paras[i-1]

def set_text(p, text):
    """保留首个 run 的格式，整段换文。"""
    runs = p.runs
    if not runs:
        r = p.add_run(text)
        return
    first = runs[0]
    first.text = text
    for r in runs[1:]:
        r._element.getparent().remove(r._element)

def insert_after(p, text):
    new = copy.deepcopy(p._element)
    for child in list(new):
        if child.tag.split('}')[-1] in ('r', 'hyperlink'):
            new.remove(child)
    p._element.addnext(new)
    np = Paragraph(new, p._parent)
    np.add_run(text)
    # 继承段落内首个 run 的字符格式
    if p.runs:
        rpr = p.runs[0]._element.rPr
        if rpr is not None:
            np.runs[0]._element.insert(0, copy.deepcopy(rpr))
    return np

def replace_in(p, old, new):
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            return True
    return False

# ---------- 1.1 目的及意义 ----------
assert P(18).text.startswith('从工程训练的角度看')
insert_after(P(18),
 '题目中的“体感”需要落到具体器件上。常见的体感输入依赖六轴惯性器件，本课题补入MPU6050'
 '（三轴加速度计加三轴陀螺仪，I2C接口，模块价约7元），与三只KY-023并接在同一条I2C总线上：'
 '摇杆给出方向与行程的连续量，六轴给出设备自身的倾斜与转动，两者互补才能覆盖“瞄准”与“转向”'
 '这类不同粒度的操作。')

assert P(19).text.startswith('本课题的目的是')
set_text(P(19),
 '本课题的目的是设计并实现一套可校准、可配置的无线体感游戏摇杆系统。系统以ESP32-S3为主控，'
 '外接三只KY-023摇杆（左右摇杆各用两轴，第三只的RY轴作线性扳机）、一只MPU6050六轴模块、'
 '三只微动按键与一块0.96英寸OLED，经1∶1电阻分压监测3V3轨电压，由移动电源或USB适配器供电；'
 '通过片上Wi-Fi与上位机、移动端组建局域网，按固定周期上报摇杆坐标、体感倾角、按键状态、'
 '链路质量与供电状态。')

assert P(20).text.startswith('在功能上')
set_text(P(20),
 '在功能上，系统需完成四轴与扳机的同步采集、滤波去抖、圆形死区与归一化映射，提供USB HID'
 '游戏控制器与UDP调试数据流两种输出；体感通道给出倾斜转向量与甩动事件，可在同一帧内与摇杆'
 '坐标融合，也可单独映射；具备一键校准、漂移检测与辅助校准建议；支持断线判定、轴值回中与'
 '自动重连；校准参数与运行配置掉电保存、上电自动加载。最终形成终端样机一套、三端程序与'
 '测试记录，并给出各项指标的实测结果与误差分析。')

# ---------- 2.1 任务 ----------
assert P(62).text.startswith('本课题的任务来自选题任务书')
set_text(P(62),
 '本课题的任务来自选题任务书，并在核对器件手册与试接电路的基础上作了两处细化：一是把器件'
 '落到具体型号，二是补上题目中“体感”对应的六轴惯性通道。任务书把系统划分为终端采集层、'
 '无线链路层、上位机与移动端层、云平台配置层：终端负责采集、滤波与本地输出，链路负责上报'
 '与断线维持，上位机与移动端负责显示、配置与调试，云平台只保存配置档案与升级包，不参与'
 '实时通路。第四层由OneNET承担，终端经MQTT上报档案、经HTTP分片拉取升级包；校园网多有'
 '客户端隔离，实时数据仍走本地UDP，云端不可达时回落到本地JSON与NVS，功能不中断，'
 '详见2.3.3与3.2。功能划分如图2.1所示。')

assert P(64).text.startswith('按此划分')
set_text(P(64), '按此划分，终端部分需完成以下八项功能。')

assert P(71).text.startswith('（7）参数存储')
set_text(P(71), '（7）参数存储。校准参数、死区半径、映射曲线与按键配置共保存四套（任务书要求不少于三套），掉电不丢失，上电自动加载最近使用的一套。')
insert_after(P(71),
 '（8）体感姿态输入。以100 Hz读取MPU6050的六轴原始数据，经互补滤波得到俯仰与横滚角，'
 '输出倾斜转向量与甩动事件；体感量以10帧/s随独立帧上报，不并入主数据帧，避免主帧变长影响延迟。')

assert P(76).text.startswith('（4）配置档案管理')
set_text(P(76),
 '（4）配置档案管理。配置档案与升级包保存在终端NVS、上位机本地与OneNET三处：终端与上位机'
 '保证断网可用，云端负责换机恢复；升级包由云端下发，校验失败自动回退到上一版本。')

# ---------- 2.2 重点内容：压缩 ----------
assert P(82).text.startswith('ESP32-S3的ADC1')
set_text(P(82),
 'ESP32-S3的ADC1可用通道有限，四轴加扳机共五路模拟量需在同一采样周期内完成转换，体感走'
 'I2C不占ADC。若阻塞式逐通道读取，通道间转换时间差会引入坐标畸变，快速推杆时表现为斜向'
 '偏移；若采样与上报共用一次循环，Wi-Fi发送的阻塞又会拉长采样周期。拟用定时器中断触发'
 '采样，中断内只置标志、不做阻塞读，把采样与发送解耦到不同任务，并以固件时间戳统计实际'
 '周期。精度上按器件手册折算有效码数，避免把理论12位当成实际精度：片上ADC在11 dB衰减下'
 '约3100 mV即饱和，KY-023两端还有0.1～0.2 V死行程，实际可用码数约3840，按任务书口径以'
 '有效码数≥1024判“有效量化≥10 bit”，静置噪声另行统计。')

assert P(84).text.startswith('平滑与延迟')
set_text(P(84),
 '平滑与延迟是一对矛盾：滑动平均点数越多静态抖动越小，群延迟越大；一阶低通截止频率越低'
 '越平滑，换向拖尾越明显。拟用三点滑动平均串联一阶低通（三点均值贡献5 ms，一阶低通取'
 'α≈0.7、τ≈2.1 ms），群延迟约7.1 ms，同时把静置标准差压到2个码值以内。死区形状同样影响'
 '手感：方形死区斜向推杆会出现“先横后斜”的折角，圆形死区按半径判定、各方向一致。拟默认'
 '取5%、允许2%至10%分档，阈值换算成码值写入配置，便于在报告中给出对照曲线。')

assert P(90).text.startswith('任务书要求同时提供')
set_text(P(90),
 '任务书要求同时提供游戏控制器与调试数据流两种输出。HID的难点在报告描述符：轴数、位宽、'
 '逻辑极值与按键位域必须与描述符严格一致，否则主机会把设备识别为普通手柄或直接枚举失败。'
 '拟基于Arduino core内置的TinyUSB，按1 ms轮询、8位轴（−127…+127）的内置描述符实现，轴值'
 '由16位归一化值降位得到，先用USB抓包确认报告长度与字段顺序，再接入游戏验证；需要更高'
 '分辨率时再切到自研复合描述符。UDP的难点在字节序与帧同步：帧头、序号与定长字段两端严格'
 '对齐，接收端按序号缺口统计丢包。两种输出共用同一套处理结果。')

assert P(92).text.startswith('参数存储要求')
set_text(P(92),
 '参数存储要求“掉电不丢、写入不卡”。NVS写入时会擦除扇区，在采样任务中同步写入会阻塞'
 '数十毫秒，故把写入放到独立任务，采用双副本加校验和，写完再切换有效标志。电源侧没有'
 '电量计，1∶1分压只能监测3V3轨电压，据此判断供电中断与轨压跌落，OLED显示轨电压与'
 'EXT/LOW状态，不折算剩余百分比。休眠在保持连接与降低功耗之间取舍：无操作30 s降频并关闭'
 'OLED，唤醒后立即恢复全速上报。')

# 新增 2.2.7
t7 = insert_after(P(92), '2.2.7  体感通道的姿态估算与量程界定')
t7.paragraph_format.first_line_indent = P(92).paragraph_format.first_line_indent
insert_after(t7,
 'MPU6050的角速度积分随时间漂移，单靠陀螺仪十几秒就能偏出数度，不能当绝对角度使用。拟'
 '采用互补滤波：以加速度计解算的重力方向作低频基准、陀螺仪积分作高频补充，时间常数取'
 '0.5 s，静态漂移可压到1°以内。体感只限定在两个场景——±30°以内的倾斜转向与短时甩动，'
 '超出区间只输出饱和标志、不做外推，口径与摇杆一致：宁可饱和，也不给不可信的角度。'
 '倾斜死区6°与甩动阈值120 °/s写入配置，与摇杆死区同表保存。')

# ---------- 2.3 实现途径 ----------
assert P(95).text.startswith('系统按“终端采集')
set_text(P(95),
 '系统按“终端采集—无线链路—上位机与移动端—云平台配置层”四层组织，数据自下而上单向上报，'
 '配置自上而下按需下发，链路中断时终端保持本地输出。终端固件采用Arduino框架'
 '（esp32 core 3.3.x），ADC、Wi-Fi、USB HID与NVS均有成熟示例，USB协议栈基于内置TinyUSB，'
 '可在四周内完成联调；HID描述符若需更细控制再切换到ESP-IDF 5.x。上位机用Qt 6与C++，图表'
 '用QtCharts；移动端复用同一套界面代码经Qt for Android部署；统计与绘图由Python脚本完成。'
 '硬件上三条通路各司其职：ADC1走模拟量，I2C（GPIO16/17）挂OLED与MPU6050两只从机，原生'
 'USB走HID，地址0x3C与0x68不冲突。云端只用OneNET的免费额度，承担档案与升级包的分发。'
 '系统总体结构如图2.2所示。')

assert P(100).text.startswith('主控选用YD-ESP32-S3')
set_text(P(100),
 '主控选用YD-ESP32-S3开发板（模组ESP32-S3-WROOM-1-N8R2），板载两路Type-C：一路USB-UART'
 '用于烧录与串口日志，一路原生USB用于HID输出。摇杆选三只KY-023五脚模块，工作在3.3 V'
 '（丝印标5 V，实际须接3V3以匹配ADC量程）：左摇杆X、Y接GPIO1、GPIO2，右摇杆X、Y接'
 'GPIO4、GPIO6，第三只仅取RY接GPIO7作扳机，各模块SW引脚不接。体感选MPU6050模块'
 '（GY-521），VCC接3V3、AD0接地，SDA、SCL与OLED共用GPIO16、GPIO17，地址0x68，只取六轴'
 '原始数据，不用其DMP。三只微动按键接GPIO18、GPIO21、GPIO47，启用内部上拉并利用模块自带'
 '10 kΩ上拉支持休眠唤醒；显示用0.96英寸SSD1306（0x3C）；板载WS2812在GPIO48。供电检测用'
 '两只1 kΩ电阻串联分压，中点接GPIO5，上端接3V3轨，固件按×2还原。全部器件插在830孔面包'
 '板上用母对母杜邦线连接，全程不焊接；USB HID取电与适配器或移动电源不得同时接入5 V轨'
 '（两路5 V直连会倒灌），二者择一。引脚对应见表2.1。')

assert P(168).text.startswith('终端软件分为四个任务')
set_text(P(168),
 '终端软件分为五个任务：采样任务由定时器以5 ms周期触发，完成五路ADC与三路GPIO读取，写入'
 '环形缓冲区；处理任务从缓冲区取数，依次执行中位值、滑动平均、一阶低通、圆形死区与分段'
 '线性映射；通信任务按100帧/s组帧经UDP发送，另以10帧/s发送心跳，检测到连续丢包时执行回中'
 '与重连；显示与存储任务负责OLED刷新、供电监测与NVS写入；体感任务以100 Hz读取MPU6050'
 '自0x3B起的14字节，互补滤波后按10帧/s以0xA8帧（6 B：俯仰、横滚、角速度模、状态位）单独'
 '上报，不并入主帧。上行主帧固定为16 B，字段见表2.2，两端按小端解析；心跳帧以magic 0xA6'
 '区分，定长20 B（上行约1.8 kB/s），携带上电时间、轨电压、低电标志、输出模式与在线客户端'
 '数，配套0xA7作ack回执。')

# ---------- 2.3.4 测试：压缩 ----------
assert P(202).text.startswith('测试在5 m同房间')
set_text(P(202),
 '测试在5 m同房间、无隔墙、常温20～26 ℃、固定信道（1、6、11之一）的条件下进行，设备与'
 '上位机先做一次往返校时，偏差控制在3 ms以内。各指标的验证途径见表2.3：采样周期用逻辑'
 '分析仪测标志翻转或以固件打点日志替代，延迟用双端时间戳统计1000帧的P50与P95，丢包用'
 'Wireshark按序号缺口统计，功耗用USB电压电流表测量，校准重复性通过连续三次校准结果比对，'
 '体感倾角以水平台与量角器逐点比对。测试数据按“日期—工况—指标编号”命名存档，报告中每个'
 '数值都能回查到原始记录。')

# 删除“判定与归档口径”长段（原文第244段）
p244 = P(244)
assert p244.text.startswith('（3）判定与归档口径')
p244._element.getparent().remove(p244._element)

# ---------- 3.1 工作条件 ----------
assert 'YD-ESP32-S3开发板1块' in P(260).text
set_text(P(260), P(260).text.replace('0.96英寸SSD1306 1块', '0.96英寸SSD1306 1块、MPU6050六轴模块1只'))

assert P(265).text.startswith('工具书主要用于')
insert_after(P(265),
 '预算是本次可行性判断的硬约束。按采购清单逐项核算：主控板32元、三只KY-023各3.4元、'
 '微动三只6.6元、OLED 13元、MPU6050 7元、面包板6元、杜邦线4元、电阻0.2元、USB电压电流表'
 '12元、结构件15元，合计约112元，落在120元以内；移动电源、万用表由实验室借用，不计支出。'
 '免焊接的装配方式同时省去了焊台、焊锡与PCB打样三项开销，又把装配工时压到一次插接。')

# ---------- 3.2 解决办法：补断句 + 风险 ----------
assert P(268).text.startswith('第四层按')
assert replace_in(P(268), '”约束；', '”约束，三条均可在答辩现场当场验证。'), 'p268 断句替换失败'

p268 = P(268)
insert_after(p268,
 '三处风险已有对策。一是器件一致性：国产MPU6050的WHO_AM_I寄存器返回值不一定为0x68，'
 '初始化改为按实测值校验，只要能读到0x3B起的原始数据即判通信成功，不依赖厂商库的固定判断。'
 '二是体感与OLED共用I2C的时序冲突：两者地址不同但共用时钟线，读体感时把时钟降到200 kHz，'
 'OLED按页刷新避开读取窗口，偶发冲突用总线重试解决。三是无线链路不稳：已按限功率与固定'
 '信道处理，若复测仍不合格，终端退回USB HID有线输出，不影响主体功能验收。')

# ---------- 指导教师意见：补体感技术点 ----------
assert P(287).text.startswith('该生通过分析任务书')
ok = replace_in(P(287), '、NVS参数持久化等核心技术点', '、NVS参数持久化以及六轴惯性数据的互补滤波与角度估算等核心技术点')
assert ok, 'p287 替换失败'

# ---------- 封面：删除孤立的“3” ----------
p1 = P(1)
assert p1.text.strip() == '3'
p1._element.getparent().remove(p1._element)

# ---------- 表1.1 本课题方案行补 MPU6050 ----------
tbl11 = None
for t in d.tables:
    txt = '\n'.join(c.text for r in t.rows for c in r.cells)
    if '现有无线摇杆（手柄）方案对比' in txt:
        tbl11 = t
assert tbl11 is not None
for r in tbl11.rows:
    for c in r.cells:
        if c.text.strip().startswith('ESP32-S3加三只KY-023'):
            c.paragraphs[0].runs[0].text = 'ESP32-S3加三只KY-023加MPU6050加Qt与Android'

# ---------- 表2.1 新增体感一行 ----------
tbl21 = None
for t in d.tables:
    txt = '\n'.join(c.text for r in t.rows for c in r.cells)
    if '引脚分配' in txt and 'GPIO1' in txt:
        tbl21 = t
assert tbl21 is not None
last_tr = tbl21.rows[-1]._tr
new_tr = copy.deepcopy(last_tr)
last_tr.addnext(new_tr)
new_table = Table(tbl21._tbl, d)
new_row = new_table.rows[-1]
vals = ['体感 MPU6050', 'GPIO16/17（与OLED共用）', 'I2C从机', '—', '地址0x68，VCC接3V3，不用DMP']
for cell, v in zip(new_row.cells, vals):
    set_text(cell.paragraphs[0], v)

# ---------- 表2.3 续表：三个重复标题格合并为一 ----------
tbl23c = None
for t in d.tables:
    first = '\n'.join(c.text for c in t.rows[0].cells)
    if first.count('主要指标与验证方法（续）') >= 3:
        tbl23c = t
assert tbl23c is not None
a, b = tbl23c.rows[0].cells[0], tbl23c.rows[0].cells[2]
merged = a.merge(b)
merged.paragraphs[0].runs[0].text = '表2.3  主要指标与验证方法（续）'
for extra in merged.paragraphs[1:]:
    extra._element.getparent().remove(extra._element)

# ---------- 正文行距：固定 20 磅 ----------
def in_multicol_table(p):
    el = p._element.getparent()
    while el is not None:
        if el.tag == qn('w:tbl'):
            tbl = Table(el, d)
            ncols = sum(1 for _ in el.find(qn('w:tblGrid')).findall(qn('w:gridCol'))) if el.find(qn('w:tblGrid')) is not None else len(tbl.columns)
            if ncols > 1:
                return True
        el = el.getparent()
    return False

n_fmt = 0
for p in d.paragraphs:
    if len(p.text.strip()) > 60:
        p.paragraph_format.line_spacing = Pt(20)
        n_fmt += 1
def walk2(container):
    global n_fmt
    for child in container.iterchildren():
        tag = child.tag.split('}')[-1]
        if tag == 'tbl':
            t = Table(child, d)
            for r in t.rows:
                for c in r.cells:
                    walk2(c._tc)
walk2(d.element.body)
for p in paras + [Paragraph(el, d) for el in d.element.body.iter(qn('w:p'))]:
    pass
print('直接段落已设行距:', n_fmt)

# ---------- 数字改黑体（沿用原稿约定） ----------
def digit_black(p):
    for r in list(p.runs):
        t = r.text
        if not re.search(r'\d', t):
            continue
        parts = re.split(r'(\d+(?:\.\d+)?)', t)
        if len(parts) == 1:
            continue
        base = copy.deepcopy(r._element)
        for ch in list(base):
            if ch.tag == qn('w:t'):
                base.remove(ch)
        idx = list(r._element).index(r._element.find(qn('w:t')))
        anchor = r._element
        prev = anchor
        for seg in parts:
            if seg == '':
                continue
            e = copy.deepcopy(base)
            tt = e.makeelement(qn('w:t'), {})
            tt.text = seg
            tt.set(qn('xml:space'), 'preserve')
            e.append(tt)
            rpr = e.find(qn('w:rPr'))
            if rpr is None:
                rpr = e.makeelement(qn('w:rPr'), {})
                e.insert(0, rpr)
            digits = bool(re.fullmatch(r'\d+(?:\.\d+)?', seg))
            rf = rpr.find(qn('w:rFonts'))
            if rf is None:
                rf = rpr.makeelement(qn('w:rFonts'), {})
                rpr.insert(0, rf)
            if digits:
                rf.set(qn('w:ascii'), '黑体')
                rf.set(qn('w:hAnsi'), '黑体')
                rf.set(qn('w:eastAsia'), '黑体')
            prev.addnext(e)
            prev = e
        anchor.getparent().remove(anchor)

for p in d.paragraphs:
    digit_black(p)
def walk3(container):
    for child in container.iterchildren():
        tag = child.tag.split('}')[-1]
        if tag == 'p':
            digit_black(Paragraph(child, d))
        elif tag == 'tbl':
            t = Table(child, d)
            for r in t.rows:
                for c in r.cells:
                    walk3(c._tc)
walk3(d.element.body)

d.save(DST)
print('saved:', DST)

# 统计
d2 = docx.Document(DST)
txt = []
def walk4(container):
    for child in container.iterchildren():
        tag = child.tag.split('}')[-1]
        if tag == 'p':
            txt.append(Paragraph(child, d2).text)
        elif tag == 'tbl':
            t = Table(child, d2)
            for r in t.rows:
                for c in r.cells:
                    walk4(c._tc)
walk4(d2.element.body)
s = re.sub(r'\s', '', '\n'.join(txt))
print('修订后总字数:', len(s))
