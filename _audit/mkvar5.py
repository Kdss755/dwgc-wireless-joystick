import shutil, copy
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import build_F as B
def mk(out, mutate=None):
    shutil.copyfile(B.T, out); d = Document(out); B.d = d
    tc = d.tables[0].rows[-1].cells[0]._tc
    B.clear(tc)
    tb = copy.deepcopy(B.A_TBL)
    if mutate: mutate(tb)
    tc.append(tb)
    tc.append(OxmlElement("w:p"))
    d.save(out)
mk(r"D:\DWGC\_audit\var_x1.docx")
def m2(tb):
    w = tb.find(qn("w:tblPr")).find(qn("w:tblW")); w.set(qn("w:type"),"dxa"); w.set(qn("w:w"),"6300")
mk(r"D:\DWGC\_audit\var_x2.docx", m2)
def m3(tb):
    pr = tb.find(qn("w:tblPr")); st = pr.find(qn("w:tblStyle")); pr.remove(st)
mk(r"D:\DWGC\_audit\var_x3.docx", m3)
print("ok")
