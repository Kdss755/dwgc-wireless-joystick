import sys
from xml.etree import ElementTree as ET
sys.stdout.reconfigure(encoding='utf-8')
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
root = ET.parse(sys.argv[1]).getroot()
for p in root.iter('{%s}p' % W):
    blips = list(p.iter('{%s}blip' % A))
    txt = ''.join(x.text or '' for x in p.iter('{%s}t' % W))
    if blips or '终端数据处理流程' in txt:
        print('==== PARA txt=%r' % txt)
        for ch in p:
            tag = ch.tag.split('}')[1]
            if tag == 'r':
                rt = ''.join(x.text or '' for x in ch.iter('{%s}t' % W))
                kinds = [c.tag.split('}')[1] for c in ch]
                print('  RUN', kinds, repr(rt[:100]))
            elif tag == 'pPr':
                continue
            else:
                print('  CHILD', tag)
        s = ET.tostring(p, encoding='unicode')
        idx = s.find('终端数据处理')
        print('  SNIP:', s[max(0, idx - 1200):idx + 400] if idx >= 0 else s[:600])