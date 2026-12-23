import sys
from xml.etree import ElementTree as ET
sys.stdout.reconfigure(encoding='utf-8')
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
ns = {'w': W}
root = ET.parse(sys.argv[1]).getroot()
want = set(int(x) for x in sys.argv[2].split(','))
# walk first table of section 2
body = root.find('w:body', ns)
tbls = [c for c in body if c.tag == '{%s}tbl' % W]
tbl = tbls[1]
cell = tbl.find('w:tr/w:tc', ns)
for i, p in enumerate(cell.findall('w:p', ns)):
    if i in want:
        txt = ''.join(x.text or '' for x in p.iter('{%s}t' % W))
        print('P%03d: %s' % (i, txt))
        print()