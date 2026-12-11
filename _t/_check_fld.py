import zipfile, re
xml = zipfile.ZipFile(r"D:\DWGC\项目问题与解决记录.docx").read("word/document.xml").decode("utf8")
print("fldChar begin", xml.count('fldCharType="begin"'))
print("fldChar end  ", xml.count('fldCharType="end"'))
print("fldChar sep  ", xml.count('fldCharType="separate"'))
print("TOC instr    ", xml.count('TOC \\o'))
print("instrText    ", xml.count("instrText"))
