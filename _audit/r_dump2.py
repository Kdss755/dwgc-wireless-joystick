import docx
from docx.oxml.ns import qn

d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")


def it():
    for tb in d.element.body.iter(qn("w:tbl")):
        for tr in tb.findall(qn("w:tr")):
            for tc in tr.findall(qn("w:tc")):
                for p in tc.findall(qn("w:p")):
                    yield p


for p in it():
    t = "".join(x.text or "" for x in p.iter(qn("w:t"))).strip()
    if t.startswith("精度方面") or "11.9" in t or "收发端口统一" in t or "心跳帧以独立" in t or "显示采用 0.96" in t or "供电由 5 V" in t:
        print("=====")
        print(t)
