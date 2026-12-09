import shutil, copy
from docx import Document
from docx.oxml.ns import qn
import build_F as B
shutil.copyfile(B.T, r"D:\DWGC\_audit\var_w0.docx")
d = Document(r"D:\DWGC\_audit\var_w0.docx"); d.save(r"D:\DWGC\_audit\var_w0.docx")
# w1: 只清空单元格并补一个空段
shutil.copyfile(B.T, r"D:\DWGC\_audit\var_w1.docx")
d = Document(r"D:\DWGC\_audit\var_w1.docx"); B.d = d
tc = d.tables[0].rows[-1].cells[0]._tc
B.clear(tc)
from docx.oxml import OxmlElement
tc.append(OxmlElement("w:p"))
d.save(r"D:\DWGC\_audit\var_w1.docx")
print("ok")
