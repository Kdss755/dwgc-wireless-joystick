from docx import Document
from docx.oxml.ns import qn
from lxml import etree

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(SRC)
tbls = [c for c in d.element.body if c.tag == qn("w:tbl")]
for fi, fr in enumerate(tbls):
    for t in fr.findall(".//" + qn("w:tbl")):
        if t is fr:
            continue
        pr = t.find(qn("w:tblPr"))
        print(fi, [ (etree.QName(c).localname, dict((etree.QName(k).localname, v) for k, v in c.attrib.items())) for c in pr if etree.QName(c).localname in ("tblInd","tblCellMar","tblLayout","tblW","jc")])
