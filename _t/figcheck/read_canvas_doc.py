import docx, sys, re
sys.stdout.reconfigure(encoding='utf-8')
from docx.text.paragraph import Paragraph
p=r'C:\Users\Admin\AppData\Local\Doubao\User Data\Default\DoubaoStorage\Aida\doubao-office\ai-edit\uZ2eOUk4bFeFNQLvbuC0QB8cXlW-1797995973813-vxmobxqoors.docx'
d=docx.Document(p)
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
allp=list(d.element.body.iter(W+'p'))
print('total paras',len(allp))
for i,el in enumerate(allp):
    t=Paragraph(el,d).text
    if re.search(r'\[\d+\]', t) and len(t)<4000:
        print(i, repr(t[:120]))
print('--- last refs area ---')
for i in range(max(0,len(allp)-30),len(allp)):
    t=Paragraph(allp[i],d).text
    if t.strip(): print(i,repr(t[:200]))
