import docx, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx.text.paragraph import Paragraph
d = docx.Document(r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx')
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
allp=list(d.element.body.iter(W+'p'))
print('total',len(allp))
for i,p in enumerate(allp):
    t=Paragraph(p,d).text
    if '参考文献' in t or 'Payankan' in t or 'Lakshmi' in t:
        print(i, repr(t[:200]))
print('--- last 60 ---')
for i in range(len(allp)-70,len(allp)):
    t=Paragraph(allp[i],d).text
    if t.strip(): print(i,repr(t[:160]))
