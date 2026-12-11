import docx
from docx.oxml.ns import qn

d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
flag = False
for tb in d.element.body.iter(qn("w:tbl")):
    for tr in tb.findall(qn("w:tr")):
        for tc in tr.findall(qn("w:tc")):
            for p in tc.findall(qn("w:p")):
                t = "".join(x.text or "" for x in p.iter(qn("w:t"))).strip()
                if t.startswith("3.1 工作条件"):
                    flag = True
                if flag and t:
                    print("*", t[:220])
