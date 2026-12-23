import sys, docx
sys.stdout.reconfigure(encoding='utf-8')
d = docx.Document(r'D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx')
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
allp = list(d.element.body.iter(W+'p'))
for i in (68,69,104,105,107,108):
    print('===== P',i,'=====')
    print(allp[i].xml)
