import sys, re, os, json, shutil
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
import docx
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

fetch = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_current.json').read_text(encoding='utf-8-sig'))
SRC = fetch['data']['document']['content']
BK = SRC + '.before_v2.docx'
shutil.copyfile(SRC, BK)
d = docx.Document(SRC)
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
allp = list(d.element.body.iter(W + 'p'))
assert len(allp) == 335, len(allp)

def set_para(pel, text):
    p = Paragraph(pel, d)
    for r in list(pel.findall(qn('w:r'))):
        pel.remove(r)
    parts = re.split(r'(\[\d+(?:[-,]\d+)*\])', text)
    for part in parts:
        if not part:
            continue
        run = p.add_run(part)
        if re.fullmatch(r'\[\d+(?:[-,]\d+)*\]', part):
            run.font.superscript = True

def set_ref_para(pel, text):
    for r in list(pel.findall(qn('w:r'))):
        pel.remove(r)
    assert not pel.findall(qn('w:hyperlink')), 'unexpected hyperlink in ref'
    p = Paragraph(pel, d)
    p.add_run(text)

checks = {
 21: '游戏外设是人机交互设备',
 22: '相关成果已在卫星通信控制',
 24: '其次，课题给出的是开放',
 25: '再次，课题覆盖了物联网工程专业',
 32: '学术研究更多集中在控制性能与应用集成上',
 35: '国内相关研究近几年增长较快',
 36: '在设备接入与上位机侧',
 37: '围绕链路质量与可维护性',
}
for i, key in checks.items():
    assert key in Paragraph(allp[i], d).text, (i, key)

set_para(allp[21],
 "游戏外设是人机交互设备中更新较快的一类。从早期的十字键手柄，到带有模拟摇杆与线性扳机的第六代主机手柄，再到集成陀螺仪、振动与力反馈的体感设备，外设的演进方向始终是让操作意图更完整、更及时地进入虚拟世界。摇杆作为其中最基本的模拟量输入部件，同时承担方向、力度与行程的连续表达，其采样精度、回中一致性与响应延迟会直接反映在射击、竞速、格斗等对微操敏感的游戏体验中，相关工程实践也围绕这些指标展开，例如通过双层均值滤波与死区抑制提升摇杆回中精度与交互稳定性[1]。")

set_para(allp[22],
 "从技术条件看，实现这样一套系统的门槛已经明显降低。以ESP32-S3为代表的集成式无线微控制器，片上集成了双核处理器、2.4 GHz Wi-Fi与低功耗蓝牙、12位逐次逼近型ADC、USB-OTG控制器与数兆字节闪存，单芯片即可承担采集、处理、无线上报与USB设备枚举。ESP-IDF与Arduino框架提供了成熟的ADC、定时器、Wi-Fi与NVS接口；Qt提供了成熟的桌面上位机开发框架，Qt for Android可把同一套界面逻辑部署到移动端，相关成果已在仪器监测[2]与盲文点显装置[3]的上位机中得到验证。这使“采集—处理—无线—显示—配置”的完整链路可以在数周内完成，适合作为物联网工程专业的综合实训课题。")

set_para(allp[24],
 "其次，课题给出的是开放、可复现的免焊接方案。全部器件采用模块化接插件，装配全程插接；固件、上位机与移动端程序均可编译，通信帧格式与校准流程公开；终端除无线上报外，还可通过原生USB枚举为标准游戏控制器，接入主机后免驱使用[4]。对使用者而言，出现漂移不必更换整只设备，执行一次一键校准即可恢复；对教学与二次开发而言，原始轴值、按键状态、链路质量与供电状态都可实时读取，便于在此基础上比较不同滤波算法、设计映射曲线或进行固件升级验证[5]。")

set_para(allp[25],
 "再次，课题覆盖了物联网工程专业的多门核心课程。硬件侧涉及模拟前端、电阻分压、电平匹配与电源管理；嵌入式侧涉及ADC多通道调度、定时器中断、数字滤波、非易失存储与USB设备枚举；通信侧涉及UDP帧协议设计、心跳与断线回中、丢包与时延统计[6]；应用侧涉及Qt界面、实时曲线绘制与Android端参数下发。与单一功能的小系统相比，本课题更接近真实产品的完整链路，能够较全面地检验从需求分析、方案论证到联调验收的能力。")

set_para(allp[32],
 "学术研究更多集中在控制性能与应用集成上。庄嘉颖等将触摸屏、摇杆、拨盘与按键结合，设计了基于STM32双MCU的多模态遥控器，并引入双层均值滤波与死区抑制，使摇杆静止波动标准差由3.2°降至0.9°、回中识别准确率达98%[1]；Sidehabi等以ESP32与PlayStation 4手柄构建相扑机器人控制系统，验证了无线手柄在实时运动控制中的可用性[7]；Lakshmi Priyaa等面向防务场景设计了基于TMS320的CAN总线摇杆接口，把摇杆模拟量转换为总线报文，用于对实时性要求较高的车载设备控制[8]。这些工作说明摇杆的价值在于“模拟量到控制指令”的转换，但重点在系统集成与接口兼容，对摇杆自身的采样校准、漂移补偿与毫秒级延迟讨论相对较少。")

set_para(allp[35],
 "国内相关研究近几年增长较快，主流路线是以ESP32或STM32作为采集核心，配合Wi-Fi或蓝牙完成数据回传。周嘉驰等设计了基于ESP32的环境监测系统，接入温湿度与VOC等传感器，验证了片上ADC与Wi-Fi在低成本采集场景下的可用性[9]；于丽平等进一步把多类传感器接入ESP32，设计了多传感器环境数据采集系统[10]；程智博等以PVDF压电薄膜为敏感元件设计无线数据采集系统，重点解决了微弱信号的调理与蓝牙无线发送问题[11]。这些工作与本题在“多路模拟量采集加无线上报”上同构，但其被测对象多为缓变量，对采样同步性与毫秒级延迟的要求远低于游戏输入。")

set_para(allp[36],
 "在设备接入与上位机侧，陈胤等基于嵌入式平台实现了USB HID鼠标模拟，给出了报告描述符配置与端点收发的具体做法，说明以微控制器原生USB模拟标准输入设备在工程上可行[4]；杜义豪等以Qt开发水质在线监测仪上位机，实现了串口通信、实时曲线与数据存储[2]；邹成洋等针对盲文点显装置设计上位机，重点解决了多设备连接与状态同步[3]；林可等则在STM32与ESP32双系统方案中讨论了任务划分与无线回传的配合[12]。")

set_para(allp[37],
 "围绕链路质量与可维护性，陈文峰对火电厂物联网无线传输的时延优化进行了分析，指出网络拓扑优化、低延迟通信协议、信号抗干扰与边缘计算是降低时延的主要措施[6]；黄河等基于HTTP协议实现了STM32的IAP远程升级，给出了升级包校验与异常回滚的处理思路[5]。在信号处理与电源侧，高俊鹏等针对微电磁力平衡传感器提出混合滤波算法，比较了滑动平均与低通滤波的组合效果[13]；林煜生在按键驱动中采用计数消抖，以软件方式替代硬件电容[14]；王慧明等从低功耗角度讨论了锂电池管理与电量估算[15]。这些方法分别对应本课题的滤波、去抖、供电监测与固件升级环节。")

REFS = [
"庄嘉颖, 李文杰, 任善君, 等. 基于STM32双MCU的人机交互遥控器设计[J]. 工业控制计算机, 2026, 39(9): 133-135, 138.",
"杜义豪, 吴嘉缙, 刘长宇. 基于Qt的水质在线监测仪的上位机设计与实现[J]. 工业控制计算机, 2026, 39(7): 78-79+82.",
"邹成洋, 梁宏博, 毛扬, 等. 基于嵌入式盲文点显装置上位机的设计与实现[J]. 计算机与数字工程, 2026, 54(9): 2627-2633.",
"陈胤, 邵翔, 吕成超, 等. 嵌入式平台USB HID模拟鼠标的设计[J]. 电子制作, 2026, 34(10): 66-69.",
"黄河, 黄大池. 一种基于HTTP协议的STM32 IAP远程升级系统设计[J]. 通信与信息技术, 2026(3): 97-102.",
"陈文峰. 火电厂自动化物联网无线传输时延优化策略研究[J]. 中国宽带, 2025, 21(9): 97-99.",
"Sidehabi S W, Mubarak M, Gani H. ESP32-based sumo robot control system using PlayStation 4 controller with semi-autonomous ultrasonic features[J]. Ilkom Jurnal Ilmiah, 2025, 17(3): 292-301.",
"Lakshmi Priyaa N S, Balasubramanian A, Tejeswar G, et al. Real-time CAN bus joystick interface with TMS320 32-bit microcontroller for defence applications[J]. IEEE Access, 2025, 13: 166729-166739.",
"周嘉驰, 刘晓芳, 薛骏诚, 等. 基于ESP32的环境监测系统的设计与实现[J]. 自动化应用, 2026, 67(21): 275-280.",
"于丽平, 张建雷. 基于ESP32与物联网的多传感器环境数据采集系统设计[J]. 机电工程技术, 2026, 55(19): 45-49.",
"程智博, 方永锋, 班雷. 基于PVDF的无线数据采集系统[J]. 现代信息科技, 2026, 10(20): 188-192.",
"林可, 张双双, 许家城, 等. 基于STM32与ESP32双系统的智能轮椅设计[J]. 物联网技术, 2026, 16(15): 109-115.",
"高俊鹏, 陈星燎, 高恩辉, 等. 一种面向微电磁力平衡传感器混合滤波算法[J]. 仪表技术与传感器, 2026(10): 23-31.",
"林煜生, 李蕴婷, 池枫. 基于计数消抖的按键驱动程序设计[J]. 电子技术, 2025, 54(8): 96-99.",
"王慧明, 刘俊翔, 刘最亮, 等. 面向煤矿物联网应用的低功耗锂电池管理系统设计[J]. 电子设计工程, 2026, 34(20): 56-61.",
]
for k, ref in enumerate(REFS):
    idx = 298 + k
    old = Paragraph(allp[idx], d).text
    assert old.startswith(f'[{k+1}]'), (idx, old[:30])
    set_ref_para(allp[idx], f'[{k+1}] {ref}')
    print('REF', k+1, '->', Paragraph(allp[idx], d).text)

d.save(SRC)
print('saved', SRC, os.path.getsize(SRC))