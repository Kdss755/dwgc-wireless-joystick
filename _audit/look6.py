from docx import Document
from docx.oxml.ns import qn

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body
paras = list(body.iter(qn("w:p")))


def txt(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


# 找到含 [n] 的段落，打印 run 结构
cnt = 0
for i, p in enumerate(paras):
    t = txt(p)
    if "[1" in t or "[2" in t:
        cnt += 1
        if cnt <= 3:
            print("=== PARA", i, t[:70])
            for r in p.findall(qn("w:r")):
                rpr = r.find(qn("w:rPr"))
                va = ""
                if rpr is not None and rpr.find(qn("w:vertAlign")) is not None:
                    va = rpr.find(qn("w:vertAlign")).get(qn("w:val"))
                print("   run", va, repr("".join(x.text or "" for x in r.findall(qn("w:t")))))

print("paras with cites:", cnt)
# 图注段落 XML
for i in (80, 114):
    print("=== CAP", i)
    print(paras[i].xml[:1500])
