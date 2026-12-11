import docx
from docx.oxml.ns import qn

d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
keys = ["11.9", "4.8", "1.4 s", "同步采样", "120", "预算", "元", "0.5 个码值", "α≈0.51", "群延迟"]
for tb in d.element.body.iter(qn("w:tbl")):
    for tr in tb.findall(qn("w:tr")):
        for tc in tr.findall(qn("w:tc")):
            for p in tc.findall(qn("w:p")):
                t = "".join(x.text or "" for x in p.iter(qn("w:t")))
                if any(k in t for k in keys):
                    print("-", t.strip()[:150])
