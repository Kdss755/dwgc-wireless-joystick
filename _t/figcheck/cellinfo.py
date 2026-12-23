import sys
from docx import Document
from docx.shared import Emu
sys.stdout.reconfigure(encoding='utf-8')
doc = Document(r'D:\DWGC\_t\figcheck\report.docx')
print('tables', len(doc.tables))
for ti, t in enumerate(doc.tables):
    print('T', ti, 'rows', len(t.rows), 'cols', len(t.columns))
    for ri, row in enumerate(t.rows):
        for ci, cell in enumerate(row.cells):
            txt = cell.text.strip().replace('\n', ' ')[:40]
            print('   ', ri, ci, 'width_twips?', cell.width, 'text:', txt)
# search paragraphs containing key text
def iter_paras(doc):
    for p in doc.paragraphs:
        yield p
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    yield p
                for t2 in cell.tables:
                    for r2 in t2.rows:
                        for c2 in r2.cells:
                            for p in c2.paragraphs:
                                yield p
for p in iter_paras(doc):
    if '坐标映射与双模输出' in p.text or '终端数据处理流程' in p.text:
        print('==== PARA:', p.text[:120])
        print('  style', p.style.name, 'align', p.alignment)
        for i, r in enumerate(p.runs):
            print('   run', i, repr(r.text[:60]), r.font.name, r.font.size, r.bold)