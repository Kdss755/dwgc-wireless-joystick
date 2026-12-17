# -*- coding: utf-8 -*-
"""修改可行性报告：替换图2.2为按报告与实际固件修订的版本，并对齐正文口径。
文本修改（对照固件/README 实际情况）：
  [25]  通信侧“心跳与退避重连” → “心跳与断线回中”
  [74]  2.1(4) 连续丢失三个心跳/三级退避 → 心跳 ack 判据（200 ms 未收到 ack 判离线，1 帧回中，ack 恢复即继续上报）
  [94]  2.2.4 同上，改为 ack 判据 + AP 模式客户端发起重连、固件不做重连冷却
  [183] 2.3.3 通信任务描述同步
  [264] 3.2 网关/端口：192.168.4.1 网关、192.168.4.2 上位机固定 IP、UDP 4210 共用、magic 分流
  [104] 图2.2 宽高按新图 1240×968 等比调整（宽不变 cx=4823460 → cy=3765411）
"""
import re, sys, zipfile, shutil, os

DOC = r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx'
NEWPNG = r'D:\DWGC\_t\edit_check\image2_new.png'
TMPOUT = r'D:\DWGC\_t\edit_check\_new.docx'

zin = zipfile.ZipFile(DOC, 'r')
items = zin.infolist()
data = {i.filename: zin.read(i.filename) for i in items}
zin.close()

xml = data['word/document.xml'].decode('utf-8')
paras = list(re.finditer(r'<w:p[ >].*?</w:p>', xml, flags=re.S))
assert len(paras) == 305, len(paras)

def ptext(s):
    return ''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', s))

RUN_RE = re.compile(r'<w:r>(?:(?!</w:r>).)*?</w:r>|<w:r [^>]*>(?:(?!</w:r>).)*?</w:r>', flags=re.S)

def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

TOKEN_RE = re.compile(r'[A-Za-z0-9][A-Za-z0-9 .\-+_/%]*[A-Za-z0-9%]|[A-Za-z0-9]|[^A-Za-z0-9]+')

def gen_runs(text):
    out = []
    for tok in TOKEN_RE.findall(text):
        if re.match(r'[A-Za-z0-9]', tok):
            rpr = ''
        else:
            rpr = '<w:rPr><w:rFonts w:hint="eastAsia"/></w:rPr>'
        out.append('<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % (rpr, esc(tok)))
    assert ''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', ''.join(out))) == text
    return ''.join(out)

def rpr_of(run_xml):
    m = re.search(r'<w:rPr>.*?</w:rPr>', run_xml, flags=re.S)
    return m.group(0) if m else ''

def rebuild_para(p_xml, i, j, new_text):
    """把段落内第 i..j 个 run（含）整体替换为按中英分段的 run 序列"""
    runs = list(RUN_RE.finditer(p_xml))
    assert 0 <= i <= j < len(runs), (i, j, len(runs))
    a = runs[i].start()
    b = runs[j].end()
    return p_xml[:a] + gen_runs(new_text) + p_xml[b:]

def replace_run(p_xml, idx, new_text):
    """保留原 run 的 rPr，仅替换文本"""
    runs = list(RUN_RE.finditer(p_xml))
    r = runs[idx].group(0)
    rpr = rpr_of(r)
    newrun = '<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % (rpr, esc(new_text))
    return p_xml[:runs[idx].start()] + newrun + p_xml[runs[idx].end():]

def check_para(i, expect_sub):
    t = ptext(paras[i].group(0))
    assert expect_sub in t, (i, expect_sub, t[:80])

# ---------- 先断言原段落内容 ----------
check_para(25, '心跳与退避重连')
check_para(74, '连续丢失三个心跳即判定断线')
check_para(94, '重连按三级退避执行')
check_para(183, '检测到连续丢包时执行回中与重连')
check_para(264, '上行端口8888、下行端口8889')
assert 'rId13' in paras[104].group(0)

# 按段索引倒序改，避免位移
p264 = paras[264].group(0)
runs264 = list(RUN_RE.finditer(p264))
print('264 runs:', len(runs264), [''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', r.group(0))) for r in runs264[16:29]])
new264 = ('，固定信道），上位机与手机连入该热点；AP网关地址192.168.4.1，上位机固定IP为192.168.4.2，'
          '三端共用UDP端口4210，按报文首字节magic分流；上位机首次运行需在防火墙中放行UDP 4210入站，'
          '更换端口后需重新放行，否则会出现“发得出去、收不回来”的现象。云端同步另需一条访问外网的通路：终端以')
new_p264 = rebuild_para(p264, 17, 27, new264)
print('264 new text tail:', ptext(new_p264)[-220:])

p183 = paras[183].group(0)
new_p183 = replace_run(p183, 17, '发送心跳，200 ms未收到ack即判定断线并把轴值回中，ack恢复即继续上报；显示与存储任务负责')
print('183 check:', ptext(new_p183)[150:260])

p94 = paras[94].group(0)
new94 = ('省电模式并固定信道，避免跳信道带来的切换开销；上报周期与心跳分离，心跳同时用于链路质量统计。'
         '断线处理以心跳回执（ack）为判据：上位机每收到一个心跳即回2 B ack，终端200 ms未收到ack即判定断线，'
         '判定后立即把轴值回中，防止角色持续移动，实测停ack后212 ms完成回中。AP模式下重连由客户端发起，'
         '固件侧不做重连冷却，ack一恢复即继续上报，满足任务书自动重连不超过3 s的要求。')
new_p94 = rebuild_para(p94, 8, 17, new94)
print('94 check:', ptext(new_p94)[-260:])

p74 = paras[74].group(0)
new74 = ('发送心跳；上位机每收到一个心跳回2 B ack（0xA7），终端200 ms未收到ack即判定断线，'
         '并在1帧内把轴值回中；ack恢复后立即继续上报。')
new_p74 = rebuild_para(p74, 10, 21, new74)
print('74 check:', ptext(new_p74))

p25 = paras[25].group(0)
new_p25 = replace_run(p25, 7, '帧协议设计、心跳与断线回中、丢包与时延统计')
print('25 check:', ptext(new_p25)[130:230])

# ---------- 组装新 document.xml（倒序替换） ----------
new_xml = xml
for m, np_ in sorted([(paras[25], new_p25), (paras[74], new_p74), (paras[94], new_p94),
                      (paras[183], new_p183), (paras[264], new_p264),
                      (paras[104], paras[104].group(0))], key=lambda x: -x[0].start()):
    new_xml = new_xml[:m.start()] + np_ + new_xml[m.end():]

# 图2.2 的标注尺寸：按 1240×968 等比改高度
cx_old, cy_old = 'cx="4823460" cy="2735580"', None
assert new_xml.count(cx_old) == 2, new_xml.count(cx_old)
png_bytes = open(NEWPNG, 'rb').read()
assert png_bytes[:8] == b'\x89PNG\r\n\x1a\n'
pw = int.from_bytes(png_bytes[16:20], 'big')
ph = int.from_bytes(png_bytes[20:24], 'big')
cy_new = round(4823460 * ph / pw)
new_xml = new_xml.replace(cx_old, 'cx="4823460" cy="%d"' % cy_new)
print('png size:', pw, ph, ' extent cy:', 2735580, '->', cy_new)

# ---------- 写新 docx ----------
data['word/document.xml'] = new_xml.encode('utf-8')
data['word/media/image2.png'] = png_bytes

with zipfile.ZipFile(TMPOUT, 'w', zipfile.ZIP_DEFLATED) as zout:
    for i in items:
        zi = zipfile.ZipInfo(i.filename, date_time=i.date_time)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = i.external_attr
        zi.internal_attr = i.internal_attr
        zi.flag_bits |= 0x800  # UTF-8 filename flag
        zout.writestr(zi, data[i.filename])

# ---------- 校验 ----------
z2 = zipfile.ZipFile(TMPOUT, 'r')
assert z2.testzip() is None
doc2 = z2.read('word/document.xml').decode('utf-8')
p2 = list(re.finditer(r'<w:p[ >].*?</w:p>', doc2, flags=re.S))
assert len(p2) == 305
t_all = '\n'.join(ptext(m.group(0)) for m in p2)
for bad in ('8888', '8889', '三级退避', '三个心跳', '退避重连', '2735580'):
    assert bad not in t_all, bad
for good in ('网关地址192.168.4.1', '上位机固定IP为192.168.4.2', 'UDP端口4210',
             '终端200 ms未收到ack即判定断线', '心跳与断线回中', '实测停ack后212 ms完成回中'):
    assert good in t_all, good
print('new docx OK, entries:', len(z2.namelist()), 'image2 bytes:', len(z2.read('word/media/image2.png')))
z2.close()
print('TMPOUT', TMPOUT, os.path.getsize(TMPOUT))