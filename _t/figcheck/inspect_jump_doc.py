import json, re, zipfile
from pathlib import Path
from lxml import etree

j = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_jump2.json').read_text(encoding='utf-8-sig'))
src = j['data']['document']['content']
z = zipfile.ZipFile(src)
xml = z.read('word/document.xml')
root = etree.fromstring(xml)
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ps = list(root.iter(W + 'p'))
print('TOTAL_P', len(ps), 'bookmarks', len(root.findall('.//' + W + 'bookmarkStart')), 'hyperlink', len(root.findall('.//' + W + 'hyperlink')))
print('trackRevisions', len(root.findall('.//' + W + 'trackRevisions')), 'ins', len(root.findall('.//' + W + 'ins')), 'del', len(root.findall('.//' + W + 'del')))
for idx in [21, 22, 24, 25, 32, 35, 36, 37, 298, 304, 312, 313]:
    p = ps[idx]
    txt = ''.join(t.text or '' for t in p.iter(W + 't'))
    print('===', idx, '===', txt[:80])
    for ch in p:
        tag = etree.QName(ch).localname
        if tag == 'r':
            rt = ''.join(t.text or '' for t in ch.iter(W + 't'))
            rPr = ch.find(W + 'rPr')
            va = rPr.find(W + 'vertAlign') if rPr is not None else None
            print('  run', repr(rt[:50]), 'sup', va is not None and va.get(W + 'val') == 'superscript')
        else:
            print('  child', tag, repr(''.join(t.text or '' for t in ch.iter(W + 't'))[:40]))
# bookmark ids/names
for b in root.findall('.//' + W + 'bookmarkStart')[:30]:
    print('BM', b.get(W + 'id'), b.get(W + 'name'))