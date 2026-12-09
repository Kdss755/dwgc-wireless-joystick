import build_F as B
# 变体：只填文字，不含表格与图片
import copy, shutil
from docx import Document
def run(with_tbl, with_img, out):
    shutil.copyfile(B.T, out)
    d = Document(out)
    tc1 = d.tables[0].rows[-1].cells[0]._tc
    tc2 = d.tables[1].rows[-1].cells[0]._tc
    tc3 = d.tables[3].rows[-1].cells[0]._tc
    B.d = d
    for tc, items in ((tc1,B.C["frame0"]),(tc2,B.C["frame1"]),(tc3,B.C["frame2"])):
        B.build(tc, [i for i in items if (with_tbl or i["t"]!="tbl") and (with_img or i["t"]!="img")])
    d.save(out)
run(False, False, r"D:\DWGC\_audit\var_a.docx")
run(True, False, r"D:\DWGC\_audit\var_b.docx")
run(True, True, r"D:\DWGC\_audit\var_c.docx")
print("built")
