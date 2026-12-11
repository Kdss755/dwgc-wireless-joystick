import docx
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")


def desc(el):
    s = "<%s %s>" % (el.tag.split("}")[1], dict((k.split("}")[1], v) for k, v in el.attrib.items()))
    return s


for tb in d.element.body.iter(qn("w:tbl")):
    for tr in tb.findall(qn("w:tr")):
        for tc in tr.findall(qn("w:tc")):
            for p in tc.findall(qn("w:p")):
                P = Paragraph(p, None)
                t = P.text.strip()
                if t.startswith("参考文献") or t.startswith("[1] ") or t.startswith("[2] ") or t.startswith("[15]"):
                    print("=====", t[:14])
                    pPr = p.find(qn("w:pPr"))
                    if pPr is not None:
                        for c in pPr:
                            print("  ", desc(c))
                    r0 = p.find(qn("w:r"))
                    if r0 is not None:
                        rPr = r0.find(qn("w:rPr"))
                        if rPr is not None:
                            for c in rPr:
                                print("    r:", desc(c))
