import re
import docx
from docx.oxml.ns import qn

SRC = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = docx.Document(SRC)
pat = re.compile(r"(\d+(?:\.\d+)?)—(\d+(?:\.\d+)?)")
count = 0

for t in d.element.body.iter(qn("w:t")):
    if not t.text or "—" not in t.text:
        continue
    new = pat.sub(lambda m: m.group(1) + "～" + m.group(2), t.text)
    if new != t.text:
        print(repr(t.text[:30]), "->", repr(new[:30]))
        t.text = new
        t.set(qn("xml:space"), "preserve")
        count += 1
d.save(SRC)
print("fixed runs:", count)
