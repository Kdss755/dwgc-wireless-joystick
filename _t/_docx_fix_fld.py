# -*- coding: utf-8 -*-
"""找出并删除孤立的域结束标记（删除目录首行时把 TOC 域的 end 留下了）"""
from docx import Document
from docx.oxml.ns import qn

DOC = r"D:\DWGC\项目问题与解决记录.docx"
doc = Document(DOC)

depth = 0
orphans = []
for el in doc.element.body.iter():
    tag = el.tag
    if tag == qn("w:fldChar"):
        t = el.get(qn("w:fldCharType"))
        if t == "begin":
            depth += 1
        elif t == "end":
            depth -= 1
            if depth < 0:
                orphans.append(el)
                depth = 0
        elif t == "separate" and depth <= 0:
            orphans.append(el)

print("孤立标记数", len(orphans))
for el in orphans:
    run = el.getparent()
    p = run.getparent()
    txt = "".join(t.text or "" for t in p.iter(qn("w:t")))[:40]
    print("  删除 run，所在段文字：", txt)
    p.remove(run)

doc.save(DOC)
print("saved")
