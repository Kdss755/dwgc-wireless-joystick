import zipfile, re, collections
from lxml import etree
SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-202301(1).docx"
z = zipfile.ZipFile(SRC)
names = [n for n in z.namelist() if n.endswith('.xml')]
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
fonts = collections.Counter()
for n in names:
    if not (n.startswith('word/document') or n.startswith('word/header') or n.startswith('word/footer') or n.startswith('word/styles') or n.startswith('word/theme')):
        continue
    root = etree.fromstring(z.read(n))
    for rf in root.iter(W+'rFonts'):
        for k, v in rf.attrib.items():
            if v and not v.startswith('var('):
                fonts[v] += 1
print("字体使用统计：")
for f, c in fonts.most_common():
    print("  %-28s %d" % (f, c))
print()
print("嵌入字体？", [n for n in z.namelist() if 'font' in n.lower()])
