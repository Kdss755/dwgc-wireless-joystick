import sys, zipfile
from docx import Document
from docx.oxml.ns import qn
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

path = sys.argv[1]
doc = Document(path)
for i, tbl in enumerate(doc.element.body.iter(W + 'tbl')):
    rows = tbl.findall(W + 'tr')
    if len(rows) < 2:
        continue
    print('### TABLE %d (%d rows)' % (i, len(rows)))
    for tr in rows:
        cells = []
        for tc in tr.findall(W + 'tc'):
            txt = ' '.join(''.join(t.text or '' for t in p.iter(W + 't')) for p in tc.findall(W + 'p'))
            cells.append(txt.strip())
        print(' | '.join(cells))
    print()
