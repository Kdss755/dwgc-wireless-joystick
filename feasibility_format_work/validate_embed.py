import zipfile
from docx import Document
p = r"D:\DWGC\feasibility_format_work\embed_test.docx"
z = zipfile.ZipFile(p)
print("bad zip entries:", z.testzip())
print("fonts parts:", [n for n in z.namelist() if n.startswith("word/fonts/")])
ct = z.read("[Content_Types].xml").decode("utf-8")
print("ct has odttf:", 'odttf' in ct)
print("settings has embedTrueTypeFonts:", b'embedTrueTypeFonts' in z.read("word/settings.xml"))
print("fontTable rels:", z.read("word/_rels/fontTable.xml.rels").decode("utf-8")[:400])
d = Document(p)
print("python-docx ok, paragraphs:", len(d.paragraphs), "tables:", len(d.tables))
import re
ft = z.read("word/fontTable.xml").decode("utf-8")
print("embedRegular count:", ft.count("embedRegular"))
print(re.findall(r'<w:font w:name="(宋体|黑体|楷体|隶书|Times New Roman)"><w:panose1[^/]*/><w:charset[^/]*/><w:family[^/]*/><w:pitch[^/]*/><w:sig[^/]*/><w:embedRegular[^/]*/>', ft))
