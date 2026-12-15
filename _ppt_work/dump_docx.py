import sys, os
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

def iter_block_items(parent):
    from docx.oxml.ns import qn
    body = parent.element.body
    for child in body.iterchildren():
        if child.tag == qn('w:p'):
            yield Paragraph(child, parent)
        elif child.tag == qn('w:tbl'):
            yield Table(child, parent)

path = sys.argv[1]
doc = Document(path)
out = []
for block in iter_block_items(doc):
    if isinstance(block, Paragraph):
        t = block.text.strip()
        if not t:
            continue
        st = block.style.name if block.style is not None else ''
        out.append(f'[{st}] {t}')
    else:
        out.append('[TABLE]')
        for row in block.rows:
            cells = []
            for c in row.cells:
                cells.append(c.text.strip().replace('\n', ' / '))
            out.append(' | '.join(cells))
        out.append('[/TABLE]')
print('\n'.join(out))
