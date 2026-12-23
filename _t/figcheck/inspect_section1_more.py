import json, zipfile
from pathlib import Path
from lxml import etree
j = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_blank.json').read_text(encoding='utf-8-sig'))
src = j['data']['document']['content']
z = zipfile.ZipFile(src)
root = etree.fromstring(z.read('word/document.xml'))
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
body = root.find(W + 'body')
tbl = list(body)[19]
cell = tbl.findall(W + 'tr')[1].find(W + 'tc')
for k, ch in enumerate(cell):
    tag = etree.QName(ch).localname
    txt = ''.join(t.text or '' for t in ch.iter(W + 't'))
    print('CHILD', k, tag, '|', txt[:60])
    if tag == 'tbl':
        print('  nested tblPr:', etree.tostring(ch.find(W + 'tblPr'), encoding='unicode')[:800])
        for ri, tr in enumerate(ch.findall(W + 'tr')):
            trPr = tr.find(W + 'trPr')
            h = None
            if trPr is not None:
                e = trPr.find(W + 'trHeight')
                if e is not None: h = (e.get(W + 'val'), e.get(W + 'hRule'))
            cells = tr.findall(W + 'tc')
            print('   R', ri, 'height', h, 'ncells', len(cells))
            for ci, tc in enumerate(cells):
                tcs = tc.find(W + 'tcPr')
                sh = None
                if tcs is not None:
                    e = tcs.find(W + 'shd')
                    if e is not None: sh = e.get(W + 'fill')
                print('      C', ci, 'shd', sh, '|', ''.join(t.text or '' for t in tc.iter(W + 't'))[:40])
# inspect paragraph 62 run rPr and normal style font
ps = list(body.iter(W + 'p'))
for i in [21, 62]:
    p = ps[i]
    runs = p.findall(W + 'r')
    print('P', i, 'runs', len(runs))
    for r in runs[:2]:
        print('  rPr', etree.tostring(r.find(W + 'rPr'), encoding='unicode') if r.find(W + 'rPr') is not None else None)
# styles default
sty = etree.fromstring(z.read('word/styles.xml'))
for s in sty.findall(W + 'style'):
    sid = s.get(W + 'styleId')
    if sid in ('a', 'Normal', '1', '2', '15'):
        print('STYLE', sid, etree.tostring(s, encoding='unicode')[:600])