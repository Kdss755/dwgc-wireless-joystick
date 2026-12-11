import docx
from lxml import etree
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
cnt = 0
for tb in d.element.body.iter(qn("w:tbl")):
    for tr in tb.findall(qn("w:tr")):
        for tc in tr.findall(qn("w:tc")):
            for p in tc.findall(qn("w:p")):
                P = Paragraph(p, None)
                t = P.text.strip()
                if t.startswith("[1] ") or t.startswith("[2] ") or t.startswith("参考文献"):
                    cnt += 1
                    print("=====", t[:16])
                    print(etree.tostring(p).decode()[:700])
print("count", cnt)
