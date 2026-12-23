import sys, copy, zipfile, os, shutil
sys.stdout.reconfigure(encoding='utf-8')
import docx
from docx.text.paragraph import Paragraph

SRC = r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx'
OUT = r'D:\DWGC\_t\figcheck\report_new.docx'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
WP = '{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
V = '{urn:schemas-microsoft-com:vml}'

d = docx.Document(SRC)
allp = list(d.element.body.iter(W + 'p'))
print('paras', len(allp))

# 1) fig 2.1 (VML pict) size -> 14.0cm x 7.45cm
shape = allp[68].find('.//' + V + 'shape')
assert shape is not None
shape.set('style', 'height:211.18pt;width:396.85pt;')
print('P68 style ->', shape.get('style'))

# 2) fig 2.2 extent -> 13.95cm x 8.70735cm
cx2, cy2 = 5022000, 3134647
pel = allp[104]
for tag, ns in ((WP + 'extent', WP), (A + 'ext', A)):
    e = pel.find('.//' + tag)
    assert e is not None, tag
    e.set('cx', str(cx2)); e.set('cy', str(cy2))
print('P104 extent updated')

# 3) fig 2.3 extent -> 14.0cm x 11.2cm
cx3, cy3 = 5040000, 4032000
pel3 = allp[107]
for tag in (WP + 'extent', A + 'ext'):
    e = pel3.find('.//' + tag)
    assert e is not None, tag
    e.set('cx', str(cx3)); e.set('cy', str(cy3))
print('P107 extent updated')

# remove caption text runs from image paragraph P107 (keep drawing run only)
p3 = Paragraph(pel3, d)
for r in list(p3.runs)[1:]:
    r._r.getparent().remove(r._r)
print('P107 text now', repr(Paragraph(pel3, d).text))

# 4) new caption paragraph for fig 2.3 copied from fig 2.2 caption (P105)
newcap = copy.deepcopy(allp[105])
wts = newcap.findall('.//' + W + 't')
assert wts
wts[0].text = '图2.3  终端数据处理流程'
for extra in wts[1:]:
    extra.getparent().remove(extra)
pel3.addnext(newcap)
print('caption inserted after P107')

# 5) §2.1(3) sentence update across runs
p73 = Paragraph(allp[73], d)
r = p73.runs
assert len(r) == 7, len(r)
r[2].text = '）坐标映射与双模输出。按校准得到的零点与极值做分段线性映射，摇杆四轴输出'
r[3].text = '±2000'
r[4].text = '、扳机输出'
r[5].text = '±1000'
r[6].text = '的归一化值（USB HID 再降位为 8 位 −127～+127）；通过USB HID枚举为标准游戏控制器，或以UDP数据流输出处理前后的轴值，两种模式可在线切换。'
print('P73 text ->', p73.text)

d.save(OUT)

# 6) replace embedded media in zip
media = {
    'word/media/image1.png': r'D:\DWGC\_t\figcheck\new_fig1.png',
    'word/media/image2.png': r'D:\DWGC\_t\figcheck\new_fig2.png',
    'word/media/image3.png': r'D:\DWGC\_t\figcheck\new_fig3.png',
}
tmp = OUT + '.tmp'
with zipfile.ZipFile(OUT, 'r') as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
    names = zin.namelist()
    for n in names:
        if n in media:
            data = open(media[n], 'rb').read()
            print('replacing', n, len(data), 'bytes')
            zout.writestr(n, data)
        else:
            zout.writestr(zin.getinfo(n), zin.read(n))
os.replace(tmp, OUT)
print('saved', OUT, os.path.getsize(OUT))
