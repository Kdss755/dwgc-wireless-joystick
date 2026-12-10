from docx import Document
from docx.oxml.ns import qn
import re
p = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(p)
body = d.element.body
kw = ["说实话","其实","说白了","挺","非常","很多","我觉得","我们","大家","其实","不卡","搞定","一下","差不多","很"]
for pp in body.iter(qn("w:p")):
    t = "".join(x.text or "" for x in pp.iter(qn("w:t")))
    for k in kw:
        if k in t:
            i = t.find(k)
            print(k, "->", t[max(0, i-14):i+14])
