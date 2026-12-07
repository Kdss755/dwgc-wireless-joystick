import zipfile, re, shutil, os
src = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
z = zipfile.ZipFile(src)
for n in z.namelist():
    if n.startswith("word/") and n.endswith(".xml"):
        s = z.read(n).decode("utf8", "ignore")
        for f in ("楷体", "隶书"):
            c = s.count(f)
            if c: print(n, f, c)
print("--- styles 里出现的字体 ---")
s = z.read("word/styles.xml").decode("utf8")
print(sorted(set(re.findall(r'w:eastAsia="([^"]+)"', s))))
