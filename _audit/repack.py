# -*- coding: utf-8 -*-
import zipfile, shutil, os, io
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
TMP=r"D:\DWGC\_audit\_repack.docx"
repl={'word/media/image1.png':r'D:\DWGC\_audit\fig_func2.png',
      'word/media/image2.png':r'D:\DWGC\_audit\fig_arch2.png'}
zin=zipfile.ZipFile(F)
zout=zipfile.ZipFile(TMP,'w',zipfile.ZIP_DEFLATED)
for item in zin.infolist():
    data=zin.read(item.filename)
    if item.filename in repl:
        data=open(repl[item.filename],'rb').read()
        print('replaced',item.filename)
    zout.writestr(item,data)
zout.close(); zin.close()
shutil.move(TMP,F)
print('done')
