from docx import Document
from docx.oxml.ns import qn

d = Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
body = d.element.body
for i, el in enumerate(body):
    tag = el.tag.split("}")[1]
    txt = "".join(el.itertext())[:26]
    extra = ""
    if tag == "p":
        pPr = el.find(qn("w:pPr"))
        if pPr is not None:
            parts = []
            for e in pPr:
                n = e.tag.split("}")[1]
                if n in ("sectPr", "pageBreakBefore", "spacing", "rPr"):
                    if n == "spacing":
                        parts.append("sp=" + e.get(qn("w:line")) + "/" + (e.get(qn("w:lineRule")) or ""))
                    elif n == "rPr":
                        sz = e.find(qn("w:sz"))
                        parts.append("sz=" + (sz.get(qn("w:val")) if sz is not None else "?"))
                    else:
                        parts.append(n)
            extra = ",".join(parts)
        if el.find(".//" + qn("w:br")) is not None:
            extra += ",BR"
    if i >= 15 and i <= 30:
        print(i, tag, repr(txt), extra)
