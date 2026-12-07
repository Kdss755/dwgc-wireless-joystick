import docx
from docx.oxml.ns import qn
from lxml import etree
p = r"李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = docx.Document(p)
out=[]
ps=d.paragraphs
def dump_para(i, label):
    out.append(f"--- {label} para[{i}] ---")
    out.append(etree.tostring(ps[i]._p, pretty_print=True, encoding='unicode')[:2500])
dump_para(13,"body-first")
dump_para(30,"caption tab1.1")
dump_para(104,"ref1")
# table cell
t=d.tables[1]
out.append("=== T1 cell(0,0) p xml ===")
out.append(etree.tostring(t.rows[0].cells[0].paragraphs[0]._p, pretty_print=True, encoding='unicode')[:1500])
out.append("=== T1 row0 trPr / tblPr ===")
out.append(etree.tostring(t._tbl.tblPr, pretty_print=True, encoding='unicode')[:1500])
out.append("=== T1 row1 xml (borders?) ===")
out.append(etree.tostring(t.rows[1]._tr, pretty_print=True, encoding='unicode')[:2000])
open('_t/fmt.txt','w',encoding='utf-8').write("\n".join(out))
print("ok")
