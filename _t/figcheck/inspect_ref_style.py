import json
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
from lxml import etree
fetch = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_current.json').read_text(encoding='utf-8-sig'))
src = fetch['data']['document']['content']
doc = Document(src)
ps = list(doc.element.body.iter(qn('w:p')))
for i in [21, 298, 299, 312]:
    el = ps[i]
    print('===', i, '===')
    print('pPr:', etree.tostring(el.find(qn('w:pPr')), encoding='unicode')[:1200] if el.find(qn('w:pPr')) is not None else None)
    rs = el.findall(qn('w:r'))
    print('direct runs:', len(rs))
    for r in rs[:4]:
        print('rPr:', etree.tostring(r.find(qn('w:rPr')), encoding='unicode')[:800] if r.find(qn('w:rPr')) is not None else None)
        print('text:', ''.join(t.text or '' for t in r.iter(qn('w:t'))))