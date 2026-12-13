# -*- coding: utf-8 -*-
"""修两处：1) 表2.3 正表与续表合并为一张、表头跨页重复；2) 2.2.7 标题套用 2.2.6 的格式。"""
import copy
import docx
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

F = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d = docx.Document(F)
body = d.element.body

def all_tables():
    return [Table(el, d) for el in body.findall('.//' + qn('w:tbl'))]

tables = all_tables()
main = next(t for t in tables if t.rows[0].cells[0].text.strip() == '任务书条款' and len(t.rows) == 6)
cont = next(t for t in tables if '（续）' in t.rows[0].cells[0].text)
print('main', len(main.rows), 'cont', len(cont.rows))

# 1) 把续表的数据行搬到正表末尾
data_rows = [r._tr for r in cont.rows[2:]]
for tr in data_rows:
    # 清掉单元格级边框，继承表级三线表边框
    for tc in tr.findall(qn('w:tc')):
        tcPr = tc.find(qn('w:tcPr'))
        if tcPr is not None:
            for tag in ('w:tcBorders',):
                el = tcPr.find(qn(tag))
                if el is not None:
                    tcPr.remove(el)
    main._tbl.append(tr)

# 删除继续表
cont._tbl.getparent().remove(cont._tbl)

# 2) 表头跨页重复
hdr_tr = main.rows[0]._tr
trPr = hdr_tr.find(qn('w:trPr'))
if trPr is None:
    trPr = hdr_tr.makeelement(qn('w:trPr'), {})
    hdr_tr.insert(0, trPr)
if trPr.find(qn('w:tblHeader')) is None:
    trPr.append(trPr.makeelement(qn('w:tblHeader'), {}))

print('合并后行数', len(main.rows))

# 3) 2.2.7 标题套用 2.2.6 标题格式
paras = []
def walk(c):
    for ch in c.iterchildren():
        tag = ch.tag.split('}')[-1]
        if tag == 'p':
            p = Paragraph(ch, d)
            if p.text.strip():
                paras.append(p)
        elif tag == 'tbl':
            for r in Table(ch, d).rows:
                for cc in r.cells:
                    walk(cc._tc)
walk(body)

h226 = next(p for p in paras if p.text.strip().startswith('2.2.6'))
h227 = next(p for p in paras if p.text.strip().startswith('2.2.7'))
# 段落属性
pPr = h226._element.find(qn('w:pPr'))
if pPr is not None:
    old = h227._element.find(qn('w:pPr'))
    if old is not None:
        h227._element.remove(old)
    h227._element.insert(0, copy.deepcopy(pPr))
# 字符属性
if h226.runs and h226.runs[0]._element.rPr is not None:
    for r in h227.runs:
        oldr = r._element.find(qn('w:rPr'))
        if oldr is not None:
            r._element.remove(oldr)
        r._element.insert(0, copy.deepcopy(h226.runs[0]._element.rPr))
print('2.2.7 标题格式已套用')

d.save(F)
print('saved')
