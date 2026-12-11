import docx
from docx.oxml.ns import qn

d = docx.Document(r"D:\DWGC\_audit\r_new10.docx")
for tb in d.element.body.iter(qn("w:tbl")):
    txt = "".join(x.text or "" for x in tb.iter(qn("w:t")))
    if "3(1)" in txt or "（续）" in txt:
        tag = "xu" if "（续）" in txt else "main"
        rows = tb.findall(qn("w:tr"))
        tblPr = tb.find(qn("w:tblPr"))
        cm = tblPr.find(qn("w:tblCellMar")) if tblPr is not None else None
        print(tag, "rows", len(rows))
        if cm is not None:
            for c in cm:
                print("   ", c.tag.split("}")[1], dict((k.split("}")[1], v) for k, v in c.attrib.items()))
        else:
            print("    no tblCellMar")
        # 行高设置
        for tr in rows[:2]:
            trPr = tr.find(qn("w:trPr"))
            if trPr is not None:
                print("    trPr:", [c.tag.split("}")[1] + str(dict((k.split("}")[1], v) for k, v in c.attrib.items())) for c in trPr])
