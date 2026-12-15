import sys
from docx import Document
from docx.oxml.ns import qn
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
path = sys.argv[1]
doc = Document(path)
trs = list(doc.element.body.iter(W + 'tr'))
print('total tr:', len(trs))
for i, tr in enumerate(trs):
    cells = []
    for tc in tr.findall(W + 'tc'):
        txt = ' '.join(''.join(t.text or '' for t in p.iter(W + 't')) for p in tc.findall(W + 'p'))
        cells.append(txt.strip())
    print(i, '|', ' | '.join(cells))
