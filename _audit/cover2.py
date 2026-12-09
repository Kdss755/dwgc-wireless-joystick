from docx import Document
from docx.oxml.ns import qn

P = r"D:\DWGC\_audit\模板A.docx"
d = Document(P)
body = d.element.body
for i in (2, 4, 7, 8, 9, 10, 11, 17, 44):
    p = body[i]
    print("=====", i)
    for r in p.findall(qn("w:r")):
        rpr = r.find(qn("w:rPr"))
        ul = "U" if (rpr is not None and rpr.find(qn("w:u")) is not None) else ""
        z = rpr.find(qn("w:sz")) if rpr is not None else None
        b = "B" if (rpr is not None and rpr.find(qn("w:b")) is not None) else ""
        t = "".join(x.text or "" for x in r.iter(qn("w:t")))
        tabs = len(r.findall(qn("w:tab")))
        print(f"  run {ul}{b} sz={z.get(qn('w:val')) if z is not None else ''} tabs={tabs} :: {t!r}")
