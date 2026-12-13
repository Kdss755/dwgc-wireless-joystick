# -*- coding: utf-8 -*-
"""对修订版做一次体检：编号、交叉引用、参考文献、字体、标点、图表。"""
import re, docx
from collections import Counter, OrderedDict
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

F = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01_修订版.docx"
d = docx.Document(F)
body = d.element.body

info = []
def info_add(*a):
    info.append(' '.join(str(x) for x in a))

# 段落收集（保持顺序，含表格内）
items = []   # (text, paragraph)
def walk(c):
    for ch in c.iterchildren():
        tag = ch.tag.split('}')[-1]
        if tag == 'p':
            p = Paragraph(ch, d)
            items.append(p)
        elif tag == 'tbl':
            for r in Table(ch, d).rows:
                for cc in r.cells:
                    walk(cc._tc)
walk(body)
texts = [p.text.strip() for p in items]
full = '\n'.join(texts)

# 1. 标题编号连续性
heads = [t for t in texts if re.match(r'^\d+(\.\d+){0,3}\s', t) and len(t) < 40]
info_add('== 标题 ==')
for h in heads:
    info_add('  ', h[:44])

# 2. 图表编号与引用
info_add('\n== 图表 ==')
figs = re.findall(r'图(\d+\.\d+)\s{1,4}\S', full)
tbls = re.findall(r'表(\d+\.\d+)\s{1,4}\S', full)
info_add('  图编号出现:', sorted(set(re.findall(r'图(\d\.\d)', full))))
info_add('  表编号出现:', sorted(set(re.findall(r'表(\d\.\d)', full))))
info_add('  图题:', [t for t in texts if re.match(r'^图\d\.\d', t)])
info_add('  表题:', [t for t in texts if re.match(r'^表\d\.\d', t)])
info_add('  内嵌图片数:', len(d.inline_shapes))
info_add('  表格数:', len(body.findall('.//' + qn('w:tbl'))))

# 3. 参考文献引用
info_add('\n== 参考文献 ==')
refs = []
for t in texts:
    m = re.match(r'^\[(\d+)\]', t)
    if m:
        refs.append(int(m.group(1)))
info_add('  文献条数:', len(refs), '序号:', refs)
cited = Counter()
for t in texts:
    if t.startswith('[') and re.match(r'^\[\d+\]', t):
        continue
    for n in re.findall(r'\[(\d{1,2})\]', t):
        cited[int(n)] += 1
info_add('  正文引用编号:', dict(sorted(cited.items())))
missing = [i for i in refs if i not in cited]
info_add('  未被引用的文献:', missing)
bad = [i for i in cited if i not in refs]
info_add('  引用了但无对应文献:', bad)
# 上标检查
sup = 0
def walk2(c):
    global sup
    for ch in c.iterchildren():
        tag = ch.tag.split('}')[-1]
        if tag == 'p':
            for r in Paragraph(ch, d).runs:
                va = r.font.superscript
                if va:
                    sup += 1
        elif tag == 'tbl':
            for r in Table(ch, d).rows:
                for cc in r.cells:
                    walk2(cc._tc)
walk2(body)
info_add('  上标 run 数:', sup)
info_add('  超链接数:', len(body.findall('.//' + qn('w:hyperlink'))), ' 书签数:', len(body.findall('.//' + qn('w:bookmarkStart'))))

# 4. 交叉引用目标是否存在
info_add('\n== 文内互引 ==')
for kw in ['2.3.3', '3.2', '2.2.7', '表2.1', '表2.2', '表2.3', '图2.1', '图2.2', '图2.3', '表1.1', '表3.1']:
    info_add(f'  {kw}: 出现 {full.count(kw)} 次')

# 5. 字体与行距
info_add('\n== 版式 ==')
sz = Counter(); fonts = Counter(); sp = Counter()
for p in items:
    t = p.text.strip()
    if not t:
        continue
    ls = p.paragraph_format.line_spacing
    if len(t) > 60:
        sp['20pt' if (ls is not None and not isinstance(ls, (int, float)) and abs(ls.pt - 20) < 0.1) else str(ls)] += 1
    for r in p.runs:
        if not r.text.strip():
            continue
        ea = None
        if r._element.rPr is not None and r._element.rPr.rFonts is not None:
            ea = r._element.rPr.rFonts.get(qn('w:eastAsia'))
        fonts[str(ea or r.font.name)] += 1
        sz[str(r.font.size.pt if r.font.size else None)] += 1
info_add('  长段落行距:', sp.most_common())
info_add('  字体分布:', fonts.most_common(8))
info_add('  字号分布:', sz.most_common(8))

# 6. 标点与常见笔误
info_add('\n== 文本检查 ==')
issues = []
for i, t in enumerate(texts):
    if not t:
        issues.append(f'  空段 #{i}')
    for pat, name in [(r'，，', '双逗号'), (r'。。', '双句号'), (r'；。', '；。'),
                      (r'  +', '连续空格'), (r'的的', '的的'), (r'[\u4e00-\u9fa5],', '中文后半角逗号')]:
        for m in re.finditer(pat, t):
            if name == '连续空格' and t.startswith('题') or name == '连续空格' and re.match(r'^(题|学|专业|学生|指导)', t):
                continue
            issues.append(f'  [{name}] {t[max(0,m.start()-10):m.start()+10]}')
info_add('  可疑点:', len(issues))
for x in issues[:25]:
    info_add(x)

# 引号配对
for t in texts:
    if t.count('“') != t.count('”'):
        info_add('  引号不配对:', t[:40])
    if t.count('（') != t.count('）'):
        info_add('  括号不配对:', t[:40])

# 7. 关键数字一致性
info_add('\n== 关键口径 ==')
for kw in ['四套', '不少于三套', '五个任务', '八项', '七项', '16 B', '20 B', '0xA8', '0x68', '112 元', '120 元']:
    info_add(f'  {kw}: {full.count(kw)}')

open(r"D:\DWGC\_audit\audit_report.txt", "w", encoding="utf-8").write('\n'.join(info))
print('\n'.join(info[:200]))
