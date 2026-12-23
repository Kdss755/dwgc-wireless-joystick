import json, zipfile, re
from pathlib import Path
from lxml import etree
j = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_blank.json').read_text(encoding='utf-8-sig'))
src = j['data']['document']['content']
z = zipfile.ZipFile(src)
xml = z.read('word/document.xml')
root = etree.fromstring(xml)
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ps = list(root.iter(W + 'p'))
print('TOTAL', len(ps))
for i in range(285, len(ps)):
    p = ps[i]
    txt = ''.join(t.text or '' for t in p.iter(W + 't'))
    ppr = p.find(W + 'pPr')
    flags = []
    if ppr is not None:
        for tag in ['pageBreakBefore', 'keepNext', 'keepLines']:
            e = ppr.find(W + tag)
            if e is not None:
                flags.append(tag + '=' + str(e.get(W + 'val')))
        pb = ppr.find(W + 'sectPr')
        if pb is not None:
            flags.append('SECTPR_IN_PPR')
    br = [b.get(W + 'type') for b in p.iter(W + 'br')]
    if br:
        flags.append('BR=' + ','.join(str(x) for x in br))
    if ppr is not None and ppr.find(W + 'spacing') is not None:
        sp = ppr.find(W + 'spacing')
        flags.append('spacing=' + str(dict(sp.attrib)))
    if txt.strip() or flags or i >= 310:
        print(i, '|', ' '.join(flags), '|', txt[:110])
# body-level sectPr
for i, ch in enumerate(root.find(W + 'body')):
    if ch.tag == W + 'sectPr':
        print('BODY_SECTPR at body child', i)
        print(etree.tostring(ch, encoding='unicode')[:1200])
# count explicit page breaks in whole doc
print('BR_ALL', len(list(root.iter(W + 'br'))), [b.get(W + 'type') for b in root.iter(W + 'br')][:20])
print('LAST_RENDERED_PAGE_BREAKS', len(list(root.iter(W + 'lastRenderedPageBreak'))))