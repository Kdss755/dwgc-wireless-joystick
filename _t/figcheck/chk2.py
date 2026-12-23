import sys, docx
sys.stdout.reconfigure(encoding='utf-8')
from docx.text.paragraph import Paragraph
d = docx.Document(r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx')
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
allp = list(d.element.body.iter(W+'p'))
for i in range(64,110):
    p=Paragraph(allp[i],d)
    xml=allp[i].xml
    mark=[]
    if 'rId15' in xml: mark.append('rId15')
    if 'rId16' in xml: mark.append('rId16')
    if 'rId17' in xml: mark.append('rId17')
    if mark: print('P',i,mark,'len',len(xml),'text',repr(p.text[:40]))
print('total',len(allp))
