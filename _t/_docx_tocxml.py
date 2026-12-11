import zipfile, re
xml = zipfile.ZipFile(r"D:\DWGC\项目问题与解决记录.docx").read("word/document.xml").decode("utf8")
i = xml.find('TOC \\o')
print("TOC 域位置", i)
seg = xml[i-400:i+200]
print(seg.replace("><", ">\n<")[:1200])
print("=== 目录标题段 ===")
j = xml.find("目")
for m in re.finditer(r"目\s*录", xml):
    k = xml.rfind("<w:p ", 0, m.start())
    k2 = xml.rfind("<w:p>", 0, m.start())
    k = max(k, k2)
    print("---", m.start())
    print(xml[k:m.start()+60].replace("><", ">\n<")[:800])
    break
