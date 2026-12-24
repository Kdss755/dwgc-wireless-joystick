import sys, zipfile, copy
from pathlib import Path
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8')
target = Path(r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx')
backup = Path(r'D:\DWGC\_backup\王阳-2025520957-李阳-物联网（3+2）-2023-01.20261224-内容表去掉行级网格前.docx')
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def q(t): return W + t

def set_borders(container, spec):
    for child in list(container):
        container.remove(child)
    for side, (val, sz) in spec.items():
        e = etree.SubElement(container, q(side))
        e.set(q('val'), val)
        if val != 'none':
            e.set(q('color'), 'auto'); e.set(q('sz'), str(sz)); e.set(q('space'), '0')

def none_borders():
    return {'top': ('none', 0), 'left': ('none', 0), 'bottom': ('none', 0), 'right': ('none', 0), 'insideH': ('none', 0), 'insideV': ('none', 0)}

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
assert len(t22.findall(q('tr'))) == 3 and len(t22c.findall(q('tr'))) == 8

# restore original trHeight of 表2.1（续）
old_heights = [tr.find(q('trPr')).find(q('trHeight')).get(q('val')) for tr in old_nts[1].findall(q('tr'))]
for tr, val in zip(t21c.findall(q('tr')), old_heights):
    tr.find(q('trPr')).find(q('trHeight')).set(q('val'), val)

# move last row (设备号) from first part of 表2.2 to continuation table right after repeated header
rows = t22.findall(q('tr'))
moved = rows[-1]
assert '设备号' in ''.join(t.text or '' for t in moved.iter(q('t')))
t22.remove(moved)
# set moved row borders as middle row of continuation table (no borders of its own)
pe = moved.find(q('tblPrEx'))
set_borders(pe.find(q('tblBorders')), none_borders())
t22c.insert(1, moved)
# ensure original header row of continuation stays first; sequence: header, 设备号, 序号, ...
print('rows now: first part', len(t22.findall(q('tr'))), 'continuation', len(t22c.findall(q('tr'))))

parts['word/document.xml'] = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as zo:
    for n, data in parts.items():
        zo.writestr(n, data)
print('moved row and restored table2.1 heights')