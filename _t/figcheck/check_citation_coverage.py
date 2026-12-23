import json, re
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
fetch = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_check.json').read_text(encoding='utf-8-sig'))
src = fetch['data']['document']['content']
doc = Document(src)
ps = list(doc.element.body.iter(qn('w:p')))
texts = [''.join(t.text or '' for t in p.iter(qn('w:t'))) for p in ps]
# find reference heading
ref_head = next(i for i,t in enumerate(texts) if '参考文献' in t.strip() and len(t.strip()) < 20)
print('REF_HEAD', ref_head, texts[ref_head])
refs = []
for i in range(ref_head+1, len(ps)):
    t = texts[i].strip()
    m = re.match(r'^\[(\d+)\]', t)
    if m:
        refs.append((int(m.group(1)), i, t[:60]))
    elif t == '':
        continue
    elif refs:
        break
print('REFS', len(refs), [r[0] for r in refs])
# citations in body before ref heading
body_cites = {}
for i in range(ref_head):
    t = texts[i]
    for m in re.finditer(r'\[(\d+)(?:\s*[-,–]\s*(\d+))?\]', t):
        a = int(m.group(1))
        b = int(m.group(2)) if m.group(2) else a
        for n in range(a, b+1):
            body_cites.setdefault(n, []).append(i)
print('CITED_UNIQUE', sorted(body_cites))
print('MISSING', [n for n,_,_ in refs if n not in body_cites])
print('EXTRA', [n for n in sorted(body_cites) if n not in [r[0] for r in refs]])
for n, idx, _ in refs:
    print(f'[{n}] count={len(body_cites.get(n, []))} paras={sorted(set(body_cites.get(n, [])))}')
# list all citations per paragraph
print('--- paragraphs with citations ---')
for i in range(ref_head):
    t = texts[i]
    cs = re.findall(r'\[\d+(?:\s*[-,–]\s*\d+)?\]', t)
    if cs:
        print(i, cs, '|', t[:80])