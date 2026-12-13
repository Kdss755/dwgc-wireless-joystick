# -*- coding: utf-8 -*-
"""恢复表2.3各行的三线表边框例外(tblPrEx)，并修正表头重复行属性顺序。"""
import copy
import docx
from docx.table import Table
from docx.oxml.ns import qn

SRC = r"D:\DWGC\_backup\可行性报告_改体感加精简前_20261212.docx"
DST = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"

def tables(path):
    d = docx.Document(path)
    return d, [Table(el, d) for el in d.element.body.findall('.//' + qn('w:tbl'))]

ds, ts = tables(SRC)
main0 = next(t for t in ts if t.rows[0].cells[0].text.strip() == '任务书条款' and len(t.rows) == 6)
cont0 = next(t for t in ts if '（续）' in t.rows[0].cells[0].text)
pr_main = [r._tr.find(qn('w:tblPrEx')) for r in main0.rows]
pr_cont = [r._tr.find(qn('w:tblPrEx')) for r in cont0.rows]

dd, td = tables(DST)
merged = next(t for t in td if t.rows[0].cells[0].text.strip() == '任务书条款' and len(t.rows) == 11)

# 清掉现有 tblPrEx 再按原样回填
for i, r in enumerate(merged.rows):
    tr = r._tr
    old = tr.find(qn('w:tblPrEx'))
    if old is not None:
        tr.remove(old)
    if i < 6:
        src_el = pr_main[i]
    else:
        src_el = pr_cont[2 + (i - 6)]
    if src_el is not None:
        tr.insert(0, copy.deepcopy(src_el))

# 表头行：cantSplit 在 tblHeader 之前
hdr = merged.rows[0]._tr
trPr = hdr.find(qn('w:trPr'))
if trPr is None:
    trPr = hdr.makeelement(qn('w:trPr'), {})
    hdr.insert(0, trPr)
for ch in list(trPr):
    trPr.remove(ch)
trPr.append(trPr.makeelement(qn('w:cantSplit'), {}))
trPr.append(trPr.makeelement(qn('w:tblHeader'), {}))

dd.save(DST)
print('回填 tblPrEx 完成，行数', len(merged.rows))
for i, r in enumerate(merged.rows):
    ex = r._tr.find(qn('w:tblPrEx'))
    print(i, 'has tblPrEx:', ex is not None)
