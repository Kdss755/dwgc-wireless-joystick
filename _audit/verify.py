import zipfile, re
from docx import Document
from docx.oxml.ns import qn

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body
hl = list(body.iter(qn("w:hyperlink")))
print("hyperlinks:", len(hl))
anchors = set()
for h in hl:
    anchors.add(h.get(qn("w:anchor")))
xml = zipfile.ZipFile(P).read("word/document.xml").decode("utf8")
bm = set(re.findall(r'w:bookmarkStart w:id="[^"]+" w:name="([^"]+)"', xml))
print("bookmarks:", sorted(b for b in bm if b.startswith("ref")))
print("anchors:", sorted(a for a in anchors if a))
print("missing:", [a for a in anchors if a and a not in bm])

# 检查 part1 末行是否细线
for t in body.iter(qn("w:tbl")):
    trs = t.findall(qn("w:tr"))
    if len(trs) == 11 and len(trs[0].findall(qn("w:tc"))) == 5:
        b = trs[-1].findall(qn("w:tc"))[0].find(qn("w:tcPr")).find(qn("w:tcBorders")).find(qn("w:bottom"))
        print("表2.1 part1 末行 bottom sz:", b.get(qn("w:sz")))
    if len(trs) == 5 and len(trs[0].findall(qn("w:tc"))) == 3:
        b = trs[-1].findall(qn("w:tc"))[0].find(qn("w:tcPr")).find(qn("w:tcBorders")).find(qn("w:bottom"))
        print("表2.3 part1 末行 bottom sz:", b.get(qn("w:sz")))
print("tables:", len(list(body.iter(qn("w:tbl")))))
