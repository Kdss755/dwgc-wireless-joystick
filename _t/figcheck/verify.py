import sys, docx, zipfile, hashlib
sys.stdout.reconfigure(encoding='utf-8')
from docx.text.paragraph import Paragraph
OUT = r'D:\DWGC\_t\figcheck\report_new.docx'
d = docx.Document(OUT)
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
allp=list(d.element.body.iter(W+'p'))
for i in range(66,112):
    p=Paragraph(allp[i],d)
    t=p.text
    if t.strip() or 'drawing' in allp[i].xml or 'pict' in allp[i].xml:
        has=('drawing' in allp[i].xml) or ('pict' in allp[i].xml)
        print(i, p.style.name, 'IMG' if has else '', repr(t[:70]))
z=zipfile.ZipFile(OUT)
for n,f in (('word/media/image1.png','new_fig1.png'),('word/media/image2.png','new_fig2.png'),('word/media/image3.png','new_fig3.png')):
    a=hashlib.md5(z.read(n)).hexdigest(); b=hashlib.md5(open(r'D:\DWGC\_t\figcheck\\'+f,'rb').read()).hexdigest()
    print(n,'match' if a==b else 'MISMATCH')
