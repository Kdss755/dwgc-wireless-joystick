import re
import docx

d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
for i, p in enumerate(d.paragraphs):
    t = p.text
    for m in re.finditer(r"[,:;.]", t):
        s = t[max(0, m.start() - 12):m.start() + 12]
        if re.search(r"[一-龥]", s):
            print(i, "|", s)
for ti, tb in enumerate(d.tables):
    for r in tb.rows:
        for c in r.cells:
            for p in c.paragraphs:
                t = p.text
                for m in re.finditer(r"[,:;.]", t):
                    s = t[max(0, m.start() - 12):m.start() + 12]
                    if re.search(r"[一-龥]", s):
                        print("T%d |" % ti, s)
