# -*- coding: utf-8 -*-
import shutil, zipfile, copy
from lxml import etree
import docx

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
src = r"D:\DWGC\_fmt\probe.docx"

def load(path):
    return docx.Document(path)

def add_para_before_table(path_out, kind):
    d = load(src)
    body = d.element.body
    kids = list(body)
    # 找到“项目可行性报告”段之后紧跟的第2章表
    for i, c in enumerate(kids):
        if etree.QName(c).localname == "tbl" and "2.本课题" in "".join(c.itertext()):
            tbl = c
            break
    if kind == "empty_before":
        p = copy.deepcopy(kids[i - 1])  # 复制前一个“项目可行性报告”段结构
        for r in p.findall(W + "r"):
            p.remove(r)
        pPr = p.find(W + "pPr")
        if pPr is not None:
            for sp in pPr.findall(W + "spacing"):
                pPr.remove(sp)
        # 去掉多余书签/属性
        tbl.addprevious(p)
    elif kind == "split_merge":
        # 删除第2章表格首个标题行的 tblPrEx 与 tcBorders，改成普通行
        pass
    d.save(path_out)
    print("saved", path_out)

add_para_before_table(r"D:\DWGC\_fmt\probe_e1.docx", "empty_before")
