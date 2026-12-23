import docx, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx.text.paragraph import Paragraph
d=docx.Document(r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx')
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
allp=list(d.element.body.iter(W+'p'))
for i in [21,22,24,25,32,35,36,37,298,299,304,312]:
    p=Paragraph(allp[i],d)
    print('==== P',i,'style',p.style.name,'====')
    for j,r in enumerate(p.runs):
        print(' run',j,'len',len(r.text),repr(r.text[:80]), 'vertAlign', r.font.superscript, r.font.subscript, 'name', r.font.name, 'size', r.font.size)
