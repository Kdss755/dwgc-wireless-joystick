from docx import Document
from docx.oxml.ns import qn
src = r'D:\DWGC\_backup\王阳-2025520957-李阳-物联网（3+2）-2023-01.20261223-111231.docx'
doc = Document(src)
ps = list(doc.element.body.iter(qn('w:p')))
print('TOTAL', len(ps))
for i in list(range(18, 40)) + list(range(296, 316)):
    el = ps[i]
    txt = ''.join(t.text or '' for t in el.iter(qn('w:t')))
    if txt.strip():
        print(f'--- {i} ---')
        print(txt)
        sup = []
        for r in el.iter(qn('w:r')):
            t = ''.join(x.text or '' for x in r.iter(qn('w:t')))
            if not t:
                continue
            rpr = r.find(qn('w:rPr'))
            va = rpr.find(qn('w:vertAlign')) if rpr is not None else None
            if va is not None and va.get(qn('w:val')) == 'superscript':
                sup.append(t)
        print('SUP:', sup)