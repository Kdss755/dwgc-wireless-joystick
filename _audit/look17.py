import zipfile, re

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
x = zipfile.ZipFile(P).read("word/document.xml").decode("utf8")
print("srcRect:", x.count("<a:srcRect"))
print(re.findall(r"<a:srcRect[^>]*>", x)[:6])
print("stretch:", x.count("<a:stretch"))
print(re.findall(r'<wp:extent[^>]*>', x))
print(re.findall(r'<a:ext[^>]*>', x))
