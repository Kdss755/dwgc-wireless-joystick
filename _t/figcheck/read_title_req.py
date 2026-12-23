import docx, sys
sys.stdout.reconfigure(encoding='utf-8')
f=r'D:\DWGC\已有资源\题目及其要求.docx'
d=docx.Document(f)
print('paras',len(d.paragraphs),'tables',len(d.tables))
from lxml import etree
xml=etree.tostring(d.element.body,encoding='unicode')
import re
txt=re.findall(r'<w:t[^>]*>([^<]*)</w:t>',xml)
print(''.join(txt))
print('--- textboxes/tables ---')
for ti,t in enumerate(d.tables):
    for row in t.rows:
        print(' | '.join(c.text.strip().replace('\n',' / ') for c in row.cells))
