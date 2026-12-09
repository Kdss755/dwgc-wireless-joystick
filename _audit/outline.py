from docx import Document
from docx.oxml.ns import qn
from lxml import etree

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(SRC)
body = d.element.body

def txt(e):
    return "".join(t.text or "" for t in e.iter(qn("w:t")))

def role(p):
    ppr = p.find(qn("w:pPr"))
    ind = ppr.find(qn("w:ind")) if ppr is not None else None
    fl = ind.get(qn("w:firstLineChars")) if ind is not None else None
    sizes = set()
    fonts = set()
    bold = False
    for r in p.findall(qn("w:r")):
        rpr = r.find(qn("w:rPr"))
        if rpr is None:
            continue
        z = rpr.find(qn("w:sz"))
        if z is not None:
            sizes.add(z.get(qn("w:val")))
        fo = rpr.find(qn("w:rFonts"))
        if fo is not None:
            fonts.add(fo.get(qn("w:eastAsia")))
        b = rpr.find(qn("w:b"))
        if b is not None and (b.get(qn("w:val")) or "1") not in ("0", "false"):
            bold = True
    return sorted(sizes), sorted(fonts), bold, fl

for idx, tbl in [(i, ch) for i, ch in enumerate(body) if etree.QName(ch).localname == "tbl"]:
    print(f"\n############ body[{idx}]")
    head = tbl.findall(qn("w:tr"))[0]
    print(" HEAD:", txt(head)[:80])
    cell = tbl.findall(qn("w:tr"))[1].findall(qn("w:tc"))[0]
    n = 0
    for ch in cell:
        ln = etree.QName(ch).localname
        if ln == "p":
            has_img = ch.find(".//" + qn("w:drawing")) is not None
            t = txt(ch).strip()
            print(f"  P{ n:02d}", role(ch), ("IMG " if has_img else ""), t[:70])
            n += 1
        elif ln == "tbl":
            rows = ch.findall(qn("w:tr"))
            cols = len(rows[0].findall(qn("w:tc")))
            print(f"  TBL {len(rows)}x{cols}: ", txt(ch)[:80].replace("\n", " "))
        else:
            print("  ", ln)
