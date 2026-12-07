import docx, re
from docx.oxml.ns import qn
p = r"李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = docx.Document(p)
body=d.element.body
out=[]
out.append("inline_shapes=%d" % len(d.inline_shapes))
# captions
for i,ch in enumerate(body.iterchildren()):
    if ch.tag!=qn('w:p'): continue
    txt="".join(n.text or "" for n in ch.iter(qn('w:t')))
    if re.match(r'^[图表]\s?\d', txt):
        sizes=set()
        for r in ch.iter(qn('w:r')):
            rp=r.find(qn('w:rPr'))
            sz=rp.find(qn('w:sz')) if rp is not None else None
            sizes.add(sz.get(qn('w:val')) if sz is not None else None)
        jc=ch.find(qn('w:pPr')).find(qn('w:jc'))
        out.append(f"body{i} cap={txt[:40]} sz={sizes} jc={jc.get(qn('w:val')) if jc is not None else None}")
# table font sizes
for ti,t in enumerate(d.tables):
    sizes={}
    for row in t.rows:
        for c in row.cells:
            for para in c.paragraphs:
                for r in para.runs:
                    k=(r.font.size.pt if r.font.size else None, r.font.name, r.font.bold)
                    sizes[str(k)]=sizes.get(str(k),0)+1
    out.append(f"T{ti} fontstat={sizes}")
# inline [n] refs in body paragraphs
out.append("=== citation runs ===")
refsec=False
for i,ch in enumerate(body.iterchildren()):
    if ch.tag!=qn('w:p'): continue
    txt="".join(n.text or "" for n in ch.iter(qn('w:t')))
    if txt.startswith("[1]") and "Payankan" in txt: refsec=True
    if refsec: continue
    for r in ch.iter(qn('w:r')):
        rt="".join(n.text or "" for n in r.iter(qn('w:t')))
        if re.search(r'\[\d+\]', rt) and len(rt)<20:
            rp=r.find(qn('w:rPr'))
            va=rp.find(qn('w:vertAlign')) if rp is not None else None
            out.append(f"body{i} run={rt!r} sup={va.get(qn('w:val')) if va is not None else None}")
open('_t\cite.txt','w',encoding='utf-8').write("\n".join(out))
print("ok")
