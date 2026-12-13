# -*- coding: utf-8 -*-
import docx
from docx.table import Table
from docx.oxml.ns import qn
F=r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d=docx.Document(F)
def get_table():
    T=[Table(el,d) for el in d.element.body.findall('.//'+qn('w:tbl'))]
    return next(x for x in T if x.rows[0].cells[0].text.strip()=='任务书条款')
def set_cell(cell,text):
    p=cell.paragraphs[0]
    for extra in cell.paragraphs[1:]:
        extra._element.getparent().remove(extra._element)
    runs=p.runs
    if runs:
        runs[0].text=text
        for r in runs[1:]:
            r._element.getparent().remove(r._element)
    else:
        p.add_run(text)
t=get_table()
c=t.rows[7].cells
set_cell(c[0],'体感通道\n本课题增设')
set_cell(c[1],'静态倾角漂移≤1°，体感通道延迟≤50 ms；倾斜范围±30°、死区6°')
set_cell(c[2],'水平台与量角器逐点比对；双端时间戳统计体感帧')
d.save(F)
t=get_table()
print('行数',len(t.rows))
for i,r in enumerate(t.rows): print(i,[x.text.strip()[:14] for x in r.cells])
