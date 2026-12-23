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
print('TBL PR', etree.tostring(tbl.find(W + 'tblPr'), encoding='unicode')[:1000])
for ri, tr in enumerate(tbl.findall(W + 'tr')):
    print('ROW', ri, 'trPr', etree.tostring(tr.find(W + 'trPr'), encoding='unicode')[:400] if tr.find(W + 'trPr') is not None else None)
    for ci, tc in enumerate(tr.findall(W + 'tc')):
        print('  CELL', ci, 'children', len(list(tc)))
        pidx = 0
        for p in tc.iter(W + 'p'):
            # global index
            gidx = list(body.iter(W + 'p')).index(p)
            txt = ''.join(t.text or '' for t in p.iter(W + 't'))
            ppr = p.find(W + 'pPr')
            props = {}
            if ppr is not None:
                for tag in ['spacing','ind','jc','rPr','pStyle']:
                    e = ppr.find(W + tag)
                    if e is not None:
                        props[tag] = dict(e.attrib)
            art = len(list(p.iter(W + 'drawing')))
            br = len(list(p.iter(W + 'br')))
            print(f'    p{gidx} len={len(txt)} draw={art} br={br} {props} | {txt[:70]}')