import sys, re
from xml.etree import ElementTree as ET
sys.stdout.reconfigure(encoding='utf-8')
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
ns = {'w': W}
root = ET.parse(sys.argv[1]).getroot()
body = root.find('w:body', ns)
# find first top-level tbl -> cell -> paragraphs
tbl = body.find('w:tbl', ns)
def find_paras(el, acc):
    for ch in el:
        tag = ch.tag.split('}')[1]
        if tag == 'p':
            acc.append(ch)
        elif tag in ('tbl', 'tc', 'tr'):
            find_paras(ch, acc)
acc = []
find_paras(tbl, acc)
# P42, P43 are in acc in order
for p in acc:
    txt = ''.join(x.text or '' for x in p.iter('{%s}t' % W))
    if '终端数据处理流程' in txt and ('P' or True):
        s = ET.tostring(p, encoding='unicode')
        # print children order summary
        for ch in p:
            tag = ch.tag.split('}')[1]
            if tag == 'r':
                rt = ''.join(x.text or '' for x in ch.iter('{%s}t' % W))
                kinds = [c.tag.split('}')[1] for c in ch]
                print('RUN', kinds, repr(rt[:80]))
            else:
                print('CHILD', tag)
        print('---raw len', len(s))
        print(s[:3000])
        break