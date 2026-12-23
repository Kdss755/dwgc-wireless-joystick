import json, zipfile
from pathlib import Path
from lxml import etree
j = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_blank.json').read_text(encoding='utf-8-sig'))
src = j['data']['document']['content']
z = zipfile.ZipFile(src)
root = etree.fromstring(z.read('word/document.xml'))
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
body = root.find(W + 'body')
# map paragraphs
ps = list(body.iter(W + 'p'))
target = ps[62]
# find body child containing target
for bi, ch in enumerate(body):
    if target in list(ch.iter(W + 'p')) or ch is target:
        print('TARGET BODY CHILD', bi, etree.QName(ch).localname)
        start = max(0, bi - 4)
        end = min(len(body), bi + 8)
        for k in range(start, end):
            el = body[k]
            tag = etree.QName(el).localname
            txt = ''.join(t.text or '' for t in el.iter(W + 't'))
            info = f'{k} {tag}'
            if tag == 'p':
                ppr = el.find(W + 'pPr')
                flags = []
                if ppr is not None:
                    for t in ['pageBreakBefore','keepNext','keepLines','sectPr']:
                        e = ppr.find(W + t)
                        if e is not None: flags.append(t)
                info += ' [' + ','.join(flags) + ']'
                info += ' | ' + txt[:160]
            elif tag == 'tbl':
                rows = el.findall(W + 'tr')
                info += f' rows={len(rows)} | ' + txt[:160]
            elif tag == 'sectPr':
                info += ' | section break'
            print(info)
        break
# print para 62 pPr full
print('--- p62 pPr ---')
ppr = target.find(W + 'pPr')
print(etree.tostring(ppr, encoding='unicode')[:1500] if ppr is not None else None)