import docx
from docx.oxml.ns import qn

d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")


def txt(el):
    return "".join(t.text or "" for t in el.iter(qn("w:t"))).strip()


seen = 0
for tb in d.element.body.iter(qn("w:tbl")):
    rows = tb.findall(qn("w:tr"))
    head = txt(rows[0]) if rows else ""
    if not head.startswith("任务书条款"):
        continue
    seen += 1
    print("=== TABLE", seen, "rows", len(rows))
    for i, tr in enumerate(rows):
        cells = [txt(tc) for tc in tr.findall(qn("w:tc"))]
        print("%d| %s" % (i, " || ".join(cells)))
