from docx import Document
from docx.oxml.ns import qn
from lxml import etree
d = Document(r"D:\DWGC\_audit\tplF.docx")
def kinds(tc):
    out=[]
    for ch in tc:
        n=etree.QName(ch).localname
        if n=="p":
            has_img = ch.find(".//"+qn("w:drawing")) is not None or ch.find(".//"+qn("w:pict")) is not None
            txt="".join(t.text or "" for t in ch.iter(qn("w:t"))).strip()
            sz=None; ea=None; b=None
            for r in ch.findall(qn("w:r")):
                rpr=r.find(qn("w:rPr"))
                if rpr is None: continue
                z=rpr.find(qn("w:sz")); f=rpr.find(qn("w:rFonts")); bb=rpr.find(qn("w:b"))
                if z is not None and sz is None: sz=z.get(qn("w:val"))
                if f is not None and ea is None: ea=f.get(qn("w:eastAsia"))
                if bb is not None and b is None: b=(bb.get(qn("w:val")) or "1")
            out.append(("IMG" if has_img else "p", sz, ea, b, txt[:22]))
        else:
            out.append((n,))
    return out
for ti in (0,1,3,5):
    tc = d.tables[ti].rows[-1].cells[0]._tc
    print("== table", ti, "children", len(list(tc)))
    for i,k in enumerate(kinds(tc)):
        print("  ", i, k)
