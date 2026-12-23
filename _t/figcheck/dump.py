import sys
from xml.etree import ElementTree as ET
p = sys.argv[1]
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
ns = {'w': W, 'a': A, 'r': R}
t = ET.parse(p)
root = t.getroot()
body = root.find('w:body', ns)
out = []
i = 0
for el in body:
    tag = el.tag.split('}')[1]
    if tag == 'p':
        txt = ''.join(x.text or '' for x in el.iter('{%s}t' % W))
        blips = [b.get('{%s}embed' % R) for b in el.iter('{%s}blip' % A)]
        draw = ''
        if blips:
            draw = '[IMG ' + ','.join(str(b) for b in blips) + ']'
        shp = len(list(el.iter('{%s}sp' % W)))
        cum = len(list(el.iter('{%s}custGeom' % W)))
        if shp or cum:
            draw += '[SHAPES sp=%d geom=%d]' % (shp, cum)
        # style
        st = el.find('w:pPr/w:pStyle', ns)
        style = st.get('{%s}val' % W) if st is not None else ''
        out.append('P%03d[%s]: %s %s' % (i, style, draw, txt))
        i += 1
    elif tag == 'tbl':
        rows = el.findall('w:tr', ns)
        out.append('TABLE rows=%d' % len(rows))
        for r in rows:
            cells = []
            for c in r.findall('w:tc', ns):
                cells.append(''.join(x.text or '' for x in c.iter('{%s}t' % W)))
            out.append('  | ' + ' | '.join(cells))
sys.stdout.reconfigure(encoding='utf-8')
print('\n'.join(out))