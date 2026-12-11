import docx
from lxml import etree

d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")
body = list(d.element.body)
for idx in (19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30):
    el = body[idx]
    x = etree.tostring(el, pretty_print=False).decode()
    x = x.split(">", 1)[1][:400] if x.startswith("<") else x
    print(idx, el.tag.split("}")[1])
    print("   ", x.replace("\n", " ")[:380])
    print()
