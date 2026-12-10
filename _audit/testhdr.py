from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def cells(tr):
    return tr.findall(qn("w:tc"))


for t in body.iter(qn("w:tbl")):
    trs = t.findall(qn("w:tr"))
    if len(trs) in (13, 11) and len(cells(trs[0])) in (5, 3):
        tr = trs[0]
        trPr = tr.find(qn("w:trPr"))
        if trPr is None:
            trPr = OxmlElement("w:trPr")
            tr.insert(0, trPr)
        trPr.append(OxmlElement("w:tblHeader"))
        print("marked", len(trs), "rows")
d.save(P)
print("ok")
