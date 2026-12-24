import sys, zipfile, shutil
from pathlib import Path
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8')
target = Path(r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx')

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def q(t): return W + t

def border_spec(top='none', bottom='none', top_sz=0, bottom_sz=0):
    return {
        'top': (top, top_sz), 'left': ('none', 0), 'bottom': (bottom, bottom_sz),
        'right': ('none', 0), 'insideH': ('none', 0), 'insideV': ('none', 0),
    }

TABLE_BORDERS = border_spec('single', 'single', 12, 12)
HEADER_ROW = border_spec('single', 'single', 12, 6)
MIDDLE_ROW = border_spec()
LAST_ROW = border_spec('none', 'single', 0, 12)

def set_borders(container, spec):
    for child in list(container):
        container.remove(child)
    for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        val, sz = spec[side]
        e = etree.SubElement(container, q(side))
        e.set(q('val'), val)
        if val != 'none':
            e.set(q('color'), 'auto')
            e.set(q('sz'), str(sz))
            e.set(q('space'), '0')

def ensure_borders(parent, tag, spec):
    container = parent.find(q(tag))
    if container is None:
        container = etree.SubElement(parent, q(tag))
    set_borders(container, spec)

def fix_content_table(tbl):
    tblPr = tbl.find(q('tblPr'))
    ensure_borders(tblPr, 'tblBorders', TABLE_BORDERS)
    rows = tbl.findall(q('tr'))
    for ri, tr in enumerate(rows):
        tblPrEx = tr.find(q('tblPrEx'))
        if tblPrEx is None:
            tblPrEx = etree.Element(q('tblPrEx'))
            tr.insert(0, tblPrEx)
        if len(rows) == 1:
            spec = border_spec('single', 'single', 12, 12)
        elif ri == 0:
            spec = HEADER_ROW
        elif ri == len(rows) - 1:
            spec = LAST_ROW
        else:
            spec = MIDDLE_ROW
        ensure_borders(tblPrEx, 'tblBorders', spec)

with zipfile.ZipFile(target) as z:
    parts = {n: z.read(n) for n in z.namelist()}
root = etree.fromstring(parts['word/document.xml'])
body = root.find(q('body'))
top_tables = [c for c in body if etree.QName(c).localname == 'tbl']
assert len(top_tables) == 4, len(top_tables)

fixed = 0
for frame in top_tables[:3]:
    for nested in frame.iter(q('tbl')):
        if nested is frame:
            continue
        fix_content_table(nested)
        fixed += 1
fix_content_table(top_tables[3])
fixed += 1

parts['word/document.xml'] = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as zo:
    for n, data in parts.items():
        zo.writestr(n, data)
print('fixed tables (row-specific borders):', fixed)