from docx import Document
from docx.oxml.ns import qn
from lxml import etree
for path in (r"D:\DWGC\_audit\tplF.docx", r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版.docx"):
    d = Document(path)
    print("===", path.split("\\")[-1])
    kids = [etree.QName(c).localname for c in d.element.body]
    print(kids[-8:])
    for c in list(d.element.body)[-6:]:
        ln = etree.QName(c).localname
        if ln == "p":
            txt = "".join(t.text or "" for t in c.iter(qn("w:t")))
            pPr = c.find(qn("w:pPr"))
            print(" p", repr(txt[:30]), [etree.QName(x).localname for x in pPr] if pPr is not None else None)
        else:
            print(" ", ln)
    for s in d.sections:
        print(" sec", s.page_height.cm if s.page_height else None, s.start_type)
