# -*- coding: utf-8 -*-
import re, shutil, copy
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
BAK = r"D:\DWGC\_backup\可行性报告_修订版_改黑体加边框前_20261207.docx"
import os
os.makedirs(os.path.dirname(BAK), exist_ok=True)
shutil.copy2(SRC, BAK)
print("backup ok")

BLACK = "黑体"
DIGITS = re.compile(r"([0-9]+)")

def make_run(src_run, text, is_digit):
    new_r = copy.deepcopy(src_run)
    rPr = new_r.find(qn("w:rPr"))
    # strip everything except rPr
    for child in list(new_r):
        if child is not rPr:
            new_r.remove(child)
    if is_digit:
        if rPr is None:
            rPr = OxmlElement("w:rPr")
            new_r.insert(0, rPr)
        rFonts = rPr.find(qn("w:rFonts"))
        if rFonts is None:
            rFonts = OxmlElement("w:rFonts")
            rPr.insert(0, rFonts)
        for attr in ("w:asciiTheme", "w:hAnsiTheme"):
            if rFonts.get(qn(attr)) is not None:
                del rFonts.attrib[qn(attr)]
        rFonts.set(qn("w:ascii"), BLACK)
        rFonts.set(qn("w:hAnsi"), BLACK)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    new_r.append(t)
    return new_r

count_par = 0
count_runs = 0

def process_paragraph(par):
    global count_par, count_runs
    changed = False
    for run in list(par.runs):
        txt = run._r_text if False else "".join(n.text or "" for n in run._r.findall(qn("w:t")))
        if not txt or not DIGITS.search(txt):
            continue
        r_el = run._r
        parent = r_el.getparent()
        if parent is None:
            continue
        # only handle simple runs (rPr + w:t only)
        kids = [c for c in r_el if c.tag != qn("w:rPr")]
        if any(c.tag != qn("w:t") for c in kids):
            # split text-only portion conservatively: still handle w:t children, keep others
            pass
        idx = list(parent).index(r_el)
        new_elems = []
        for child in [c for c in r_el if c.tag != qn("w:rPr")]:
            if child.tag == qn("w:t"):
                for piece in DIGITS.split(child.text or ""):
                    if piece == "":
                        continue
                    new_elems.append(make_run(r_el, piece, bool(DIGITS.fullmatch(piece))))
            else:
                keep = copy.deepcopy(r_el)
                for c2 in list(keep):
                    if c2.tag != qn("w:rPr"):
                        keep.remove(c2)
                keep.append(copy.deepcopy(child))
                new_elems.append(keep)
        for offset, el in enumerate(new_elems):
            parent.insert(idx + offset, el)
        parent.remove(r_el)
        changed = True
        count_runs += 1
    if changed:
        count_par += 1

doc = Document(SRC)
paras = doc.paragraphs
print("total paragraphs", len(paras))
for par in paras[:103]:   # 0..102, 102 = "3.3  参考文献" heading
    process_paragraph(par)
print("body paragraphs processed", count_par, "runs split", count_runs)

tcount = 0
for tbl in doc.tables:
    for row in tbl.rows:
        for cell in row.cells:
            for par in cell.paragraphs:
                process_paragraph(par)
print("after tables: runs split total", count_runs)

# ---- page border on section 1 (body pages) ----
def add_border(sectPr, offset="text", space="24", sz="4", val="single", color="auto"):
    old = sectPr.find(qn("w:pgBorders"))
    if old is not None:
        sectPr.remove(old)
    pgb = OxmlElement("w:pgBorders")
    pgb.set(qn("w:offsetFrom"), offset)
    for side in ("top", "left", "bottom", "right"):
        e = OxmlElement("w:" + side)
        e.set(qn("w:val"), val)
        e.set(qn("w:sz"), sz)
        e.set(qn("w:space"), space)
        e.set(qn("w:color"), color)
        pgb.append(e)
    # insert after pgMar
    pgMar = sectPr.find(qn("w:pgMar"))
    if pgMar is not None:
        pgMar.addnext(pgb)
    else:
        sectPr.insert(0, pgb)
    return pgb

print("sections", len(doc.sections))
target = doc.sections[1]._sectPr
add_border(target)
print("border ok:", "pgBorders" in target.xml)

doc.save(SRC)
print("saved")
