import zipfile, re
SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
z = zipfile.ZipFile(SRC)
ft = z.read('word/fontTable.xml').decode('utf-8')
print("fontTable len", len(ft))
print(ft[:1500])
print("...")
print("names:", re.findall(r'<w:font w:name="([^"]+)"', ft))
st = z.read('word/settings.xml').decode('utf-8')
print("settings len", len(st))
print(st[:900])
print("包含 embedTrueTypeFonts:", 'embedTrueTypeFonts' in st)
print("[Content_Types] default odttf:", 'odttf' in z.read('[Content_Types].xml').decode('utf-8'))
