import sys, zipfile
from pathlib import Path
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8')
target = Path(r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx')
backup = Path(r'D:\DWGC\_backup\王阳-2025520957-李阳-物联网（3+2）-2023-01.20261224-内容表去掉行级网格前.docx')
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def q(t): return W + t

def border_spec(top='none', bottom='none', top_sz=0, bottom_sz=0):
    return {'top': (top, top_sz), 'left': ('none', 0), 'bottom': (bottom, bottom_sz),
            'right': ('none', 0), 'insideH': ('none', 0), 'insideV': ('none', 0)}

def set_borders(container, spec):
    for child in list(container):
        container.remove(child)
    for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        val, sz = spec[side]
        e = etree.SubElement(container, q(side))
        e.set(q('val'), val)
        if val != 'none':
            e.set(q('color'), 'auto'); e.set(q('sz'), str(sz)); e.set(q('space'), '0')

with zipfile.ZipFile(target) as z:
    parts = {n: z.read(n) for n in z.namelist()}
with zipfile.ZipFile(backup) as z:
    old_root = etree.fromstring(z.read('word/document.xml'))
old_body = old_root.find(q('body'))
old_top = [c for c in old_body if etree.QName(c).localname == 'tbl']
old_nts = [n for n in old_top[1].iter(q('tbl')) if n is not old_top[1]]

root = etree.fromstring(parts['word/document.xml'])
body = root.find(q('body'))
top = [c for c in body if etree.QName(c).localname == 'tbl']
nts = [n for n in top[1].iter(q('tbl')) if n is not top[1]]
t21c, t22, t22c = nts[1], nts[2], nts[3]

# move 设备号 row back from continuation table to end of first 表2.2 part
moved = t22c.findall(q('tr'))[0]
assert '设备号' in ''.join(t.text or '' for t in moved.iter(q('t')))
t22c.remove(moved)
t22.append(moved)
set_borders(moved.find(q('tblPrEx')).find(q('tblBorders')), border_spec('none', 'single', 0, 12))
assert len(t22.findall(q('tr'))) == 3 and len(t22c.findall(q('tr'))) == 8
print('table2.2 rows restored:', len(t22.findall(q('tr'))), len(t22c.findall(q('tr'))))

# shrink 表2.1（续）row minimum heights a little more to recover one row on page 10
old_heights = [int(tr.find(q('trPr')).find(q('trHeight')).get(q('val'))) for tr in old_nts[1].findall(q('tr'))]
for tr, old in zip(t21c.findall(q('tr')), old_heights):
    h = tr.find(q('trPr')).find(q('trHeight'))
    new = max(312, old - 60)
    h.set(q('val'), str(new))
    print('height', old, '->', new)

parts['word/document.xml'] = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as zo:
    for n, data in parts.items():
        zo.writestr(n, data)
print('saved')