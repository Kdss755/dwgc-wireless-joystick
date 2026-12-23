import zipfile
z=zipfile.ZipFile(r'D:\DWGC\已有资源\题目及其要求.docx')
for n in z.namelist():
    print(n, z.getinfo(n).file_size)
