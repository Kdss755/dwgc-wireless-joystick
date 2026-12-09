import shutil
from docx import Document
import build_F as B
def run(idx, out):
    shutil.copyfile(B.T, out)
    d = Document(out); B.d = d
    tcs = [d.tables[0].rows[-1].cells[0]._tc, d.tables[1].rows[-1].cells[0]._tc, d.tables[3].rows[-1].cells[0]._tc]
    items = [B.C["frame0"], B.C["frame1"], B.C["frame2"]]
    sel = items[idx]
    B.build(tcs[idx], [i for i in sel if i["t"]=="tbl"])
    d.save(out)
for i,n in ((0,"s1"),(1,"s2"),(2,"s3")):
    run(i, r"D:\DWGC\_audit\var_t%s.docx" % n)
print("ok")
