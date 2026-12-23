import docx, sys
sys.stdout.reconfigure(encoding='utf-8')
from docx.text.paragraph import Paragraph
d = docx.Document(r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx')
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
allp=list(d.element.body.iter(W+'p'))
print('===== REFS =====')
for i in range(297,313):
    print(i, Paragraph(allp[i],d).text)
print('===== CITATIONS =====')
import re
for i,p in enumerate(allp):
    t=Paragraph(p,d).text
    if re.search(r'\[\d+\]', t) and i not in range(297,313):
        print('P',i, t)
        print()
