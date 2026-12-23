import docx, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx.text.paragraph import Paragraph
d = docx.Document(r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx')
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main','wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'}
allp = d.element.body.findall('.//w:p', ns)
i=0
for pel in allp:
    p = Paragraph(pel, d)
    blips = pel.findall('.//a:blip', ns)
    if blips or '终端数据处理流程' in p.text or '系统总体结构' in p.text or '功能模块' in p.text or '坐标映射与双模输出' in p.text:
        print('P', i, 'style', p.style.name, p.style.style_id, 'align', p.alignment, 'text=', repr(p.text))
        print('  runs:', [(r.text, str(r.font.size), r.font.name) for r in p.runs])
        for b in blips:
            rid = b.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
            print('  blip rid', rid)
            ext = pel.find('.//wp:extent', ns)
            print('  extent', ext.get('cx'), ext.get('cy'))
    i += 1
