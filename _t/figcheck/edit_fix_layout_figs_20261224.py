import sys, zipfile, shutil, copy, hashlib
from pathlib import Path
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8')
W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W = '{%s}' % W_NS

src = Path(r'C:\Users\Admin\AppData\Local\Doubao\User Data\Default\DoubaoStorage\Aida\doubao-office\ai-edit\uZ2eOUk4bFeFNQLvbuC0QB8cXlW-1798099698885-26gb04ii04j.docx')
backup = Path(r'D:\DWGC\_backup\王阳-2025520957-李阳-物联网（3+2）-2023-01.20261224-版式与图片修改前.docx')
out = Path(r'D:\DWGC\_t\figcheck\updated_20261224_layout_figs.docx')
figs = Path(r'D:\DWGC\_t\figcheck\figs_simple')

shutil.copy2(src, backup)
print('backup:', backup.exists(), backup.stat().st_size)

with zipfile.ZipFile(src) as z:
    parts = {n: z.read(n) for n in z.namelist()}
    infos = {i.filename: i for i in z.infolist()}

root = etree.fromstring(parts['word/document.xml'])
body = root.find(W+'body')
paras = list(root.iter(W+'p'))

def ptext(p):
    return ''.join(t.text or '' for t in p.iter(W+'t'))

def replace_in_para(p, old, new):
    if old == '':
        return False
    for r in p.iter(W+'r'):
        for t in r.findall(W+'t'):
            if t.text and old in t.text:
                t.text = t.text.replace(old, new, 1)
                return True
    return False

# 1) 精简第1章约4行，消除第5页近空白页
replacements = [
    ('更完整、更及时', '更及时'),
    ('从技术条件看，实现这套系统的门槛已明显降低。', '从技术条件看，实现门槛已明显降低。'),
    ('ESP32-S3单芯片集成了双核处理器、Wi-Fi、低功耗蓝牙、12位ADC、USB-OTG与闪存，可承担采集、处理、无线上报和USB设备枚举；', 'ESP32-S3单芯片集成双核处理器、Wi-Fi、12位ADC、USB-OTG与闪存，可承担采集、处理、无线上报和USB枚举；'),
    ('整个“采集—处理—无线—显示—配置”链路可在数周内完成，适合作为物联网工程专业的综合实训课题。', '该链路可在数周内完成，适合作为实训课题。'),
    ('本课题的意义，在于把“输出稳定”拆成可测量、可复现的工程指标。', '本课题把“输出稳定”拆成可测量、可复现的工程指标。'),
    ('课题通过固定周期采样、滑动平均与一阶低通、圆形死区与分段线性映射控制中位偏差、回中抖动与端点误差，并用双端时间戳统计端到端延迟的P50和P95，使“低延迟”成为可验收的数值。', '课题用固定周期采样、滑动平均、一阶低通、圆形死区与分段线性映射控制中位偏差、回中抖动与端点误差，并用双端时间戳统计端到端延迟P50和P95，使“低延迟”可验收。'),
    ('其次，课题采用开放、可复现的免焊接方案。全部器件模块化插接；', '其次，课题采用开放、可复现的免焊接方案：器件模块化插接；'),
    ('对教学与二次开发而言，原始轴值、按键、链路和供电状态都可实时读取，便于比较滤波算法或调整映射曲线，后续还可借鉴STM32 IAP方案进行远程固件升级', '原始轴值、按键、链路与供电状态均可实时读取，便于比较滤波算法或调整映射曲线，并可借鉴STM32 IAP方案远程升级'),
    ('再次，课题覆盖物联网工程专业的多门核心课程：', '课题还覆盖物联网工程专业的多门核心课程：'),
    ('相比单一功能的小系统，本课题更接近真实产品的完整链路。', ''),
    ('本课题的难点不在单个模块，而在模块之间的时序配合：', '本课题的难点在模块间的时序配合：'),
    ('题目中的“体感”则落到MPU6050六轴模块上，与OLED共用I2C总线：', '题目中的“体感”由MPU6050六轴模块承担，与OLED共用I2C：'),
    ('摇杆给出方向与行程，六轴给出设备自身的倾斜与转动，两者互补，覆盖“瞄准”和“转向”等不同粒度的操作。', '摇杆给方向与行程，六轴给倾斜与转动，两者互补，覆盖“瞄准”和“转向”等操作。'),
    ('本课题的目的是设计并实现一套可校准、可配置的无线体感游戏摇杆系统。', '本课题设计并实现一套可校准、可配置的无线体感游戏摇杆系统。'),
    ('最终形成终端样机一套、三端程序与测试记录，并给出各项指标的实测结果与误差分析。', '最终形成终端样机、三端程序与测试记录，并给出各项指标的实测结果与误差分析。'),
    ('这些产品延迟、续航与手感成熟，但协议与固件不公开，校准和映射参数也不向用户开放。', '这些产品成熟，但协议与固件不公开，校准与映射参数也不开放。'),
    ('USB-IF发布的HID类规范则定义了游戏控制器等设备的上报格式与描述符结构，使自研设备按报告描述符描述数据布局即可免驱接入主机。', 'USB-IF的HID类规范定义了游戏控制器等设备的上报格式与描述符结构，按报告描述符组织数据即可免驱接入主机。'),
    ('这些工作与本题“多路模拟量采集加无线上报”的思路相同，但被测对象多为缓变量，对采样同步性和毫秒级延迟的要求远低于游戏输入。', '这些工作与本题“多路采集加无线上报”思路相同，但被测对象多为缓变量，对采样同步与毫秒级延迟要求较低。'),
    ('这类双系统分工，为本课题“采集控制加无线上报”的架构提供了参考。', '这种双系统分工为本课题“采集控制加无线上报”架构提供了参考。'),
]
applied = 0
for old, new in replacements:
    ok = False
    for p in paras:
        if replace_in_para(p, old, new):
            ok = True; applied += 1; break
    if not ok:
        print('MISS REPLACE:', old[:40])
print('replacements applied', applied, '/', len(replacements))

# 2) 表题设置 keepNext，与表格同页
def add_keepnext(p):
    ppr = p.find(W+'pPr')
    if ppr is None:
        ppr = etree.SubElement(p, W+'pPr')
        p.insert(0, ppr)
    for k in ppr.findall(W+'keepNext'):
        ppr.remove(k)
    kn = etree.Element(W+'keepNext'); kn.set(W+'val','true')
    idx = 1 if (len(ppr) and ppr[0].tag == W+'pStyle') else 0
    ppr.insert(idx, kn)

caption_prefixes = ['表1.1', '表2.1', '表2.2', '表2.3', '表2.4', '表3.1']
cap_count = 0
for p in paras:
    t = ptext(p).strip()
    if any(t.startswith(x + '  ') or t.startswith(x + ' ') for x in caption_prefixes) and len(t) < 50:
        add_keepnext(p); cap_count += 1
        print('caption keepNext:', t)
print('captions', cap_count)

# 3) 内容表头行保留 keepNext，数据行去掉 keepNext，允许跨页并重复表头
content_tables = []
for tbl in root.iter(W+'tbl'):
    rows = tbl.findall(W+'tr')
    if len(rows) < 2:
        continue
    first = ' | '.join(ptext(tc).strip() for tc in rows[0].findall(W+'tc'))
    if any(k in first for k in ['方案类型','信号','字段','任务书条款','指标（任务书条款）','类别']):
        content_tables.append((tbl, rows, first))
print('content tables:', [(len(rows), f[:30]) for _,rows,f in content_tables])
for tbl, rows, first in content_tables:
    removed = 0
    for tr in rows[1:]:
        for p in tr.iter(W+'p'):
            ppr = p.find(W+'pPr')
            if ppr is not None:
                for k in ppr.findall(W+'keepNext'):
                    ppr.remove(k); removed += 1
    print('removed data-row keepNext', removed, 'from', first[:20])

# 4) 把第2章末的分节符从表格单元格移到正文层，避免章节标题错位
moved = False
for p in list(paras):
    ppr = p.find(W+'pPr')
    if ppr is None:
        continue
    sp = ppr.find(W+'sectPr')
    if sp is None:
        continue
    parent = p.getparent()
    if parent.tag != W+'tc':
        continue
    if ptext(p).strip() != '':
        continue
    # 找到包含它的第2章外层表
    anc = parent
    while anc is not None and anc.tag != W+'tbl':
        anc = anc.getparent()
    if anc is None:
        continue
    if '2.本课题的任务' not in ''.join(ptext(x) for x in anc.iter(W+'p')):
        continue
    newp = etree.Element(W+'p')
    newp.append(copy.deepcopy(ppr))
    parent.remove(p)
    idx = list(body).index(anc)
    body.insert(idx+1, newp)
    moved = True
    print('moved sectPr out of table after TBL index', idx)
    break
print('sectPr moved:', moved)

# 5) 去掉参考文献[15]的段前分页
removed_pb = False
for p in paras:
    if ptext(p).strip().startswith('[15]'):
        ppr = p.find(W+'pPr')
        if ppr is not None:
            for pb in ppr.findall(W+'pageBreakBefore'):
                ppr.remove(pb); removed_pb = True
print('removed ref15 pageBreakBefore:', removed_pb)

# 6) 统一各级小标题为纯黑，清理可能造成发灰的字符效果
heading_count = 0
for p in paras:
    ppr = p.find(W+'pPr')
    if ppr is None:
        continue
    ps = ppr.find(W+'pStyle')
    if ps is None or ps.get(W+'val') != '15':
        continue
    heading_count += 1
    # paragraph mark rPr
    prpr = ppr.find(W+'rPr')
    if prpr is not None:
        c = prpr.find(W+'color')
        if c is None:
            c = etree.SubElement(prpr, W+'color')
        c.set(W+'val','000000')
        for a in ['themeColor','themeTint','themeShade']:
            if a in c.attrib: del c.attrib[a]
    for r in p.findall(W+'r'):
        rpr = r.find(W+'rPr')
        if rpr is None:
            rpr = etree.Element(W+'rPr'); r.insert(0, rpr)
        c = rpr.find(W+'color')
        if c is None:
            c = etree.Element(W+'color'); rpr.append(c)
        c.set(W+'val','000000')
        for a in ['themeColor','themeTint','themeShade']:
            if a in c.attrib: del c.attrib[a]
        for tag in ['highlight','shd','effect','em','vanish']:
            for x in rpr.findall(W+tag):
                rpr.remove(x)
print('normalized headings:', heading_count)

# 7) 替换三张图片
new_media = {
    'word/media/image1.png': (figs/'image1.png').read_bytes(),
    'word/media/image2.png': (figs/'image2.png').read_bytes(),
    'word/media/image3.png': (figs/'image3.png').read_bytes(),
}
for k,v in new_media.items():
    print('media', k, len(parts[k]), '->', len(v), hashlib.sha256(v).hexdigest()[:10])
    parts[k] = v

parts['word/document.xml'] = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)

with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for name in parts:
        zi = infos.get(name)
        if zi is not None:
            z.writestr(zi, parts[name])
        else:
            z.writestr(name, parts[name])
print('WROTE', out, out.stat().st_size)