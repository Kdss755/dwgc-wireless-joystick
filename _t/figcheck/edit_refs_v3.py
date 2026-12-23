import sys, re, os, hashlib, json, copy
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
import docx
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

SRC = r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx'
EXPECT_HASH = '7f9585ddd62d11537abdbbe739e897cd36ab5975d8cfd466ad2625d86a8d193a'
h = hashlib.sha256(Path(SRC).read_bytes()).hexdigest()
assert h == EXPECT_HASH, ('file changed', h)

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

old37 = Paragraph(allp[37], d).text
assert old37.startswith('围绕链路质量与可维护性') and old37.endswith('固件升级环节。'), old37
new37 = old37[:-len('这些方法分别对应本课题的滤波、去抖、供电监测与固件升级环节。')] + \
 '这些方法分别对应本课题的滤波、去抖、供电监测与固件升级环节。在交互终端形态上，Melo等面向低成本虚拟现实交互设计了集成六轴惯性测量单元与低功耗蓝牙通信的ECO-STICK控制器，初步实验显示其具有较低延迟与良好交互体验[16]，为轻量化无线体感终端的设计提供了参考。'
set_para(allp[37], new37)

# reference 16: clone the last reference paragraph to preserve paragraph formatting, replace its runs
assert Paragraph(allp[312], d).text.startswith('[15] 王慧明')
newp = copy.deepcopy(allp[312])
for r in list(newp.findall(qn('w:r'))):
    newp.remove(r)
allp[312].addnext(newp)
p16 = Paragraph(newp, d)
p16.add_run('[16] Melo V H B, Oliveira S M R, Sousa A R M, et al. ECO-STICK: Integrated control with ecological elements for interactive solutions in the Amazon[C]//Proceedings of the 2026 ACM International Conference on Interactive Media Experiences. New York: ACM, 2026: 597-601.')

d.save(SRC)
print('saved', SRC, os.path.getsize(SRC))
print('P37=', Paragraph(allp[37], d).text)
print('REF16=', Paragraph(newp, d).text)
print('TOTAL_P=', len(list(d.element.body.iter(W + 'p'))))
print('SHA256=', hashlib.sha256(Path(SRC).read_bytes()).hexdigest())