import collections
from docx import Document
from docx.oxml.ns import qn
from lxml import etree

P = r"D:\DWGC\_audit\模板A.docx"
d = Document(P)
print("=== headers/footers ===")
for i, s in enumerate(d.sections):
    for kind, hf in (("H", s.header), ("F", s.footer)):
        t = "".join(x.text or "" for x in hf._element.iter(qn("w:t"))).strip()
        print(f" sec{i} {kind} linked={hf.is_linked_to_previous} :: {t[:40]}")

body = d.element.body
def txt(e):
    return "".join(t.text or "" for t in e.iter(qn("w:t")))

print("\n=== §1 table internals ===")
t = body[45]
cell = t.findall(qn("w:tr"))[1].findall(qn("w:tc"))[0]
cnt = collections.Counter()
sp = collections.Counter()
for p in cell.iter(qn("w:p")):
    ppr = p.find(qn("w:pPr"))
    st = ppr.find(qn("w:pStyle")) if ppr is not None else None
    sid = st.get(qn("w:val")) if st is not None else ""
    s = ppr.find(qn("w:spacing")) if ppr is not None else None
    sp[(sid, s.get(qn("w:line")) if s is not None else None)] += 1
    for r in p.findall(qn("w:r")):
        rpr = r.find(qn("w:rPr"))
        f = z = b = ""
        if rpr is not None:
            fo = rpr.find(qn("w:rFonts"))
            f = ((fo.get(qn("w:eastAsia")) or "") + "/" + (fo.get(qn("w:ascii")) or "")) if fo is not None else ""
            zz = rpr.find(qn("w:sz"))
            z = zz.get(qn("w:val")) if zz is not None else ""
            b = "B" if rpr.find(qn("w:b")) is not None else ""
        if "".join(x.text or "" for x in r.iter(qn("w:t"))).strip():
            cnt[(f, z, b)] += 1
print("paragraph style/line:", dict(sp))
print("run fonts:", dict(cnt))
print("\n=== 模板A 表格 56/58/61/63 结构 ===")
for idx in (56, 58, 61, 63):
    tt = body[idx]
    rows = tt.findall(qn("w:tr"))
    print(idx, "rows", len(rows), "text:", txt(tt)[:60])
