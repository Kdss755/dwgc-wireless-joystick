# -*- coding: utf-8 -*-
import zipfile, io
from PIL import Image
p=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
z=zipfile.ZipFile(p)
for n in z.namelist():
    if n.startswith('word/media/'):
        b=z.read(n); im=Image.open(io.BytesIO(b))
        print(n, len(b), im.size)
