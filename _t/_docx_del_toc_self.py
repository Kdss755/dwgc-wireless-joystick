import re, zipfile
from docx import Document
from docx.oxml.ns import qn
p = r"D:\DWGC\项目问题与解决记录.docx"
d = Document(p)
# 列宽一致性
for ti,t in enumerate(d.tables):
    grid=[int(g.get(qn("w:w"))) for g in t._tbl.tblGrid.gridCol_lst]
    ok=True
    for row in t.rows:
        w=[int(tc.find(qn("w:tcPr")).find(qn("w:tcW")).get(qn("w:w"))) for tc in row._tr.findall(qn("w:tc"))]
        if w!=grid: ok=False; print("  不一致行宽度",w)
    print(f"表{ti} grid={grid} 全部一致={ok}")
# 删自引用条目
removed=[]
for para in list(d.paragraphs):
    tx = para.text.strip()
    if para.style.name.lower().startswith("toc") and (tx.startswith("目") and "录" in tx[:4]):
        removed.append(tx)
        para._p.getparent().remove(para._p)
print("删除条目：", removed)
d.save(p)
