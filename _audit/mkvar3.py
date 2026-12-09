import shutil, copy
from docx import Document
from docx.oxml.ns import qn
import build_F as B
def base(out):
    shutil.copyfile(B.T, out); d = Document(out); B.d = d; return d
d = base(r"D:\DWGC\_audit\var_u1.docx")
tc = d.tables[0].rows[-1].cells[0]._tc
B.clear(tc)
tc.append(copy.deepcopy(B.A_TBL))
d.save(r"D:\DWGC\_audit\var_u1.docx")
# u2: 去掉重复 paraId
d = base(r"D:\DWGC\_audit\var_u2.docx")
tc2 = d.tables[0].rows[-1].cells[0]._tc
B.clear(tc2); B.d = d
B.build(tc2, [i for i in B.C["frame0"] if i["t"]=="tbl"])
import itertools
cnt = itertools.count(1000)
for el in d.element.body.iter():
    for k,v in list(el.attrib.items()):
        if "paraId" in k or "textId" in k:
            el.set(k, "%08X" % next(cnt))
d.save(r"D:\DWGC\_audit\var_u2.docx")
print("ok")
