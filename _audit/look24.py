from docx import Document
from docx.oxml.ns import qn

d = Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")


def dump(tb, label):
    rows = tb.findall(qn("w:tr"))
    print("=== %s rows=%d first=%r" % (label, len(rows), "".join(rows[0].itertext())[:24]))
    for idx in (0, 1, len(rows) - 1):
        trPr = rows[idx].find(qn("w:trPr"))
        b = {}
        if trPr is not None:
            for e in trPr:
                n = e.tag.split("}")[1]
                if n.endswith("Border"):
                    b[n.replace("Border", "")] = (e.get(qn("w:val")), e.get(qn("w:sz")))
        print("   r%d %s" % (idx, b))


def walk(tb, depth=0):
    dump(tb, "depth%d" % depth)
    for tr in tb.findall(qn("w:tr")):
        for tc in tr.findall(qn("w:tc")):
            for sub in tc.findall(qn("w:tbl")):
                walk(sub, depth + 1)
    for sub in tb.findall(qn("w:tbl")):
        walk(sub, depth + 1)


for i, tb in enumerate(d.tables):
    walk(tb._tbl, 0)
