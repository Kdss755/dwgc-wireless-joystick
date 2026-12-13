# -*- coding: utf-8 -*-
import copy
from lxml import etree
import docx

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
src = r"D:\DWGC\_fmt\probe.docx"

def find_ch2_tbl(body):
    for c in body:
        if etree.QName(c).localname == "tbl" and "2.本课题" in "".join(c.itertext()):
            return c
    return None

def unwrap(path_out):
    d = docx.Document(src)
    body = d.element.body
    tbl = find_ch2_tbl(body)
    rows = tbl.findall(W + "tr")
    body_tc = rows[1].find(W + "tc")
    # 取出单元格里的内容（段落与嵌套表）
    new_nodes = []
    for ch in list(body_tc):
        if etree.QName(ch).localname in ("p", "tbl"):
            new_nodes.append(ch)
    for nd in new_nodes:
        tbl.addprevious(nd)
    tbl.getparent().remove(tbl)
    d.save(path_out)
    print("unwrap saved", path_out)

def merge_rows(path_out):
    d = docx.Document(src)
    body = d.element.body
    tbl = find_ch2_tbl(body)
    rows = tbl.findall(W + "tr")
    tc0 = rows[0].find(W + "tc")
    tc1 = rows[1].find(W + "tc")
    for ch in list(tc1):
        if etree.QName(ch).localname in ("p", "tbl"):
            tc0.append(ch)
    tbl.remove(rows[1])
    d.save(path_out)
    print("merge saved", path_out)

unwrap(r"D:\DWGC\_fmt\probe_e3.docx")
merge_rows(r"D:\DWGC\_fmt\probe_e4.docx")
