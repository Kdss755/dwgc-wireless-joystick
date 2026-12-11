import zipfile, re
p = r"D:\DWGC\项目问题与解决记录.docx"
xml = zipfile.ZipFile(p).read("word/document.xml").decode("utf8")
print("len", len(xml))
print("instrText 次数", xml.count("instrText"))
print("TOC 域", xml.count("TOC"))
print("PAGEREF", xml.count("PAGEREF"))
m = re.findall(r"<w:instrText[^>]*>([^<]*)</w:instrText>", xml)[:10]
print(m)
