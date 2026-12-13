# -*- coding: utf-8 -*-
import zipfile, io
from PIL import Image
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
z=zipfile.ZipFile(F)
for n in z.namelist():
    if n.startswith('word/media/'):
        im=Image.open(io.BytesIO(z.read(n)))
        print(n, im.size, round(im.size[0]/im.size[1],3))
z.close()
for f in ['fig_func2.png','fig_arch2.png','fig_flow2.png']:
    im=Image.open(r"D:\DWGC\_audit\\"+f)
    print(f, im.size, round(im.size[0]/im.size[1],3))
