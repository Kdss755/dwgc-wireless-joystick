import sys, zipfile, copy
from pathlib import Path
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8')
p = Path(r'C:\Users\Admin\AppData\Local\Doubao\User Data\Default\DoubaoStorage\Aida\doubao-office\ai-edit\uZ2eOUk4bFeFNQLvbuC0QB8cXlW-1798104649776-5vol03nw0ux.docx')
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def q(t): return W + t

def set_borders(container, spec):
    # remove existing border children then append in schema order
    for child in list(container):
        container.remove(child)
    for side, (val, sz) in spec.items():
        e = etree.SubElement(container, q(side))
        e.set(q('val'), val)
        if val != 'none':
            e.set(q('color'), 'auto')
            e.set(q('sz'), str(sz))
            e.set(q('space'), '0')

with zipfile.ZipFile(p) as z:
    parts = {n: z.read(n) for n in z.namelist()}
root = etree.fromstring(parts['word/document.xml'])
body = root.find(q('body'))
top_tables = [c for c in body if etree.QName(c).localname == 'tbl']
assert len(top_tables) == 4
teacher = top_tables[3]
rows = teacher.findall(q('tr'))
assert len(rows) == 2

table_spec = {
    'top': ('single', 12), 'left': ('none', 0), 'bottom': ('single', 12),
    'right': ('none', 0), 'insideH': ('none', 0), 'insideV': ('none', 0),
}
# table-level borders
tblPr = teacher.find(q('tblPr'))
set_borders(tblPr.find(q('tblBorders')), table_spec)

# row-level exceptions must also be changed, otherwise they override table borders
for tr in rows:
    tblPrEx = tr.find(q('tblPrEx'))
    if tblPrEx is not None:
        tb = tblPrEx.find(q('tblBorders'))
        if tb is not None:
            set_borders(tb, table_spec)

# cell-level borders: three-line only
row_specs = [
    {'top': ('single', 12), 'left': ('none', 0), 'bottom': ('single', 6), 'right': ('none', 0)},
    {'top': ('none', 0), 'left': ('none', 0), 'bottom': ('single', 12), 'right': ('none', 0)},
]
for tr, spec in zip(rows, row_specs):
    for tc in tr.findall(q('tc')):
        tcPr = tc.find(q('tcPr'))
        tb = tcPr.find(q('tcBorders'))
        if tb is None:
            tb = etree.SubElement(tcPr, q('tcBorders'))
        set_borders(tb, spec)

parts['word/document.xml'] = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
with zipfile.ZipFile(p, 'w', zipfile.ZIP_DEFLATED) as zo:
    for n, data in parts.items():
        zo.writestr(n, data)
print('teacher table converted to three-line:', p)
for tr in teacher.findall(q('tr')):
    tc = tr.find(q('tc'))
    print('row borders:', [(etree.QName(e).localname, e.get(q('val')), e.get(q('sz'))) for e in tc.find(q('tcPr')).find(q('tcBorders'))])