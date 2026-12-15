import sys, os, zipfile
from docx import Document
from docx.oxml.ns import qn
from lxml import etree

path = sys.argv[1]
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

def para_text(p):
    return ''.join(t.text or '' for t in p.iter(W + 't')).strip()

def cell_text(tc, depth):
    parts = []
    for child in tc:
        if child.tag == W + 'p':
            t = para_text(child)
            if t:
                parts.append(t)
        elif child.tag == W + 'tbl':
            parts.append('[NESTED]')
            parts.append(render_tbl(child, depth + 1))
    return ' / '.join(parts)

def render_tbl(tbl, depth=0):
    lines = []
    rows = tbl.findall(W + 'tr')
    lines.append('%sTABLE %dx?' % ('  ' * depth, len(rows)))
    for tr in rows:
        cells = []
        for tc in tr.findall(W + 'tc'):
            cells.append(cell_text(tc, depth))
        lines.append('%s  | ' % ('  ' * depth) + ' | '.join(cells))
    return '\n'.join(lines)

doc = Document(path)
body = doc.element.body
out = []
for child in body:
    if child.tag == W + 'p':
        t = para_text(child)
        if t:
            out.append(t)
    elif child.tag == W + 'tbl':
        out.append(render_tbl(child))
print('\n'.join(out))

z = zipfile.ZipFile(path)
print('\n=== MEDIA ===')
for n in z.namelist():
    if n.startswith('word/media/'):
        print(n, z.getinfo(n).file_size)
