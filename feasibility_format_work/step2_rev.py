# -*- coding: utf-8 -*-
"""第二步：由底稿重算引用锚点，生成 docx_citations 的 operations.json（修订版）。"""
import json
import re
from docx import Document

SOURCE = r"D:\DWGC\feasibility_format_work\SOURCE_DOCX.docx"
OUT = r"D:\DWGC\feasibility_format_work\operations.json"
COUNT = 15
BANNED = '“”‘’'

doc = Document(SOURCE)
body = doc.element.body
all_text = '\n'.join(p.text for p in doc.paragraphs)

refs = {}
for p in doc.paragraphs:
    m = re.match(r'^\[(\d+)\]\s+(.*)$', p.text, re.S)
    if m:
        refs[int(m.group(1))] = re.sub(r'\s+', ' ', m.group(2).strip())
assert len(refs) == COUNT, len(refs)

paras = [p for p in doc.paragraphs if p._p.getparent() is body]
cites = []
for p in paras:
    if re.match(r'^\[\d+\]', p.text.strip()):
        continue
    cursor = ''
    for r in p.runs:
        t = r.text or ''
        if r.font.superscript and re.fullmatch(r'(\[\d+\])+', t.strip()):
            for token in re.findall(r'\[\d+\]', t):
                num = int(token[1:-1])
                anchor = None
                for L in (10, 12, 14, 16, 18, 20, 24):
                    cand = cursor[-L:]
                    if len(cand) < L or cand.strip() != cand:
                        continue
                    if any(ch in cand for ch in BANNED):
                        continue
                    if all_text.count(cand) == 1:
                        anchor = cand
                        break
                if anchor is None:
                    anchor = cursor[-14:]
                cites.append({'old': num, 'anchor': anchor})
            continue
        cursor += t

entries = [{'text': refs[i], 'bookmark': 'Ref%02d' % i} for i in range(1, COUNT + 1)]

groups = {}
for c in cites:
    groups.setdefault(c['anchor'], []).append(c)

ordered = []
for c in cites:
    g = groups[c['anchor']]
    if len(g) > 1 and g[-1] is not c:
        continue
    if len(g) > 1:
        ordered.extend(reversed(g))
    else:
        ordered.append(c)

ops = [{'op': 'number', 'entries': entries}]
for c in ordered:
    ops.append({
        'op': 'cite',
        'bookmark': 'Ref%02d' % c['old'],
        'anchor': {'text': c['anchor'], 'position': 'after'},
        'superscript': True,
    })

with open(OUT, 'w', encoding='utf-8') as f:
    json.dump({'version': 1, 'operations': ops}, f, ensure_ascii=False, indent=2)

print('cites', len(cites), 'ops', len(ops))
for c in ordered:
    print(c['old'], '->', c['anchor'])
