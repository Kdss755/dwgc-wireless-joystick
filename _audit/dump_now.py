import docx, os, sys

files = {
    'taskbook': r'D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统设计与实现（含技术指标）.docx',
    'feasibility': r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx',
    'quant': r'D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx',
}

out_dir = r'D:\DWGC\_audit\now_dump'
os.makedirs(out_dir, exist_ok=True)

for tag, path in files.items():
    d = docx.Document(path)
    lines = []
    body = d.element.body
    # iterate in document order
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    for child in body.iterchildren():
        if child.tag.endswith('}p'):
            t = Paragraph(child, d).text.strip()
            if t:
                lines.append(t)
        elif child.tag.endswith('}tbl'):
            tb = Table(child, d)
            lines.append('[TABLE]')
            for row in tb.rows:
                cells = []
                for c in row.cells:
                    cells.append(' '.join(c.text.split()))
                lines.append(' | '.join(cells))
            lines.append('[/TABLE]')
    txt = '\n'.join(lines)
    out = os.path.join(out_dir, tag + '.txt')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(txt)
    print(f'{tag}: chars={len(txt)} paragraphs={len(d.paragraphs)} tables={len(d.tables)} -> {out}')