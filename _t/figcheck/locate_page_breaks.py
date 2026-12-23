import json, zipfile
from pathlib import Path
from lxml import etree
j = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_blank.json').read_text(encoding='utf-8-sig'))
src = j['data']['document']['content']
z = zipfile.ZipFile(src)
root = etree.fromstring(z.read('word/document.xml'))
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
ps = list(root.iter(W + 'p'))
for i,p in enumerate(ps):
    brs = [b for b in p.iter(W + 'br') if b.get(W + 'type') == 'page']
    if brs:
        txt = ''.join(t.text or '' for t in p.iter(W + 't'))
        print('PAGEBREAK in para', i, '|', txt[:120])
        for b in brs:
            par = b.getparent()
            print('  parent', etree.QName(par).localname, 'grand', etree.QName(par.getparent()).localname)
# find text of screenshot line
needle = '数据包延迟拆解到环节'
for i,p in enumerate(ps):
    txt = ''.join(t.text or '' for t in p.iter(W + 't'))
    if needle in txt:
        print('FOUND', i, txt)