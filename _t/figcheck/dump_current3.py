import json
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn

fetch = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_current.json').read_text(encoding='utf-8-sig'))
src = fetch['data']['document']['content']
doc = Document(src)
ps = list(doc.element.body.iter(qn('w:p')))
print('TOTAL', len(ps))
for i in list(range(18, 46)) + list(range(296, 316)):
    el = ps[i]
    txt = ''.join(t.text or '' for t in el.iter(qn('w:t')))
    print(f'--- {i} ---')
    print(txt)
    # print runs with superscript info
    runs = [r for r in el.iter(qn('w:r'))]
    sup = []
    for r in runs:
        t = ''.join(x.text or '' for x in r.iter(qn('w:t')))
        if not t:
            continue
        rpr = r.find(qn('w:rPr'))
        is_sup = rpr is not None and rpr.find(qn('w:vertAlign')) is not None and rpr.find(qn('w:vertAlign')).get(qn('w:val')) == 'superscript'
        if is_sup:
            sup.append(t)
    print('SUP:', sup)