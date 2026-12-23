import zipfile
z=zipfile.ZipFile(r'D:\DWGC\已有资源\题目及其要求.docx')
open(r'D:\DWGC\_t\figcheck\标题要求_1.png','wb').write(z.read('word/media/image1.png'))
open(r'D:\DWGC\_t\figcheck\标题要求_2.png','wb').write(z.read('word/media/image2.png'))
print('ok')
