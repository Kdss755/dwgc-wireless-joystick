import json, re, os, copy, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

j = json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_jump2.json').read_text(encoding='utf-8-sig'))
SRC = j['data']['document']['content']
BK = SRC + '.before_jumps.docx'
import shutil
shutil.copyfile(SRC, BK)
doc = Document(SRC)
body = doc.element.body

def make_text_run(rpr, text):
    r = OxmlElement('w:r')
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    t = OxmlElement('w:t')
    t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    t.text = text
    r.append(t)
    return r

def make_hyperlink(anchor, rpr, text):
    h = OxmlElement('w:hyperlink')
    h.set(qn('w:anchor'), anchor)
    h.set(qn('w:history'), '1')
    h.append(make_text_run(rpr, text))
    return h

def make_bm_start(bid, name):
    b = OxmlElement('w:bookmarkStart')
    b.set(qn('w:id'), str(bid))
    b.set(qn('w:name'), name)
    return b

def make_bm_end(bid):
    b = OxmlElement('w:bookmarkEnd')
    b.set(qn('w:id'), str(bid))
    return b

# all bookmarks currently present
starts = list(body.iter(qn('w:bookmarkStart')))
ends = list(body.iter(qn('w:bookmarkEnd')))
print('before bookmarks', [(s.get(qn('w:id')), s.get(qn('w:name'))) for s in starts])
maxid = max([int(s.get(qn('w:id'))) for s in starts] + [int(e.get(qn('w:id'))) for e in ends] + [0])
next_id = max(maxid + 1, 100)

ps = list(body.iter(qn('w:p')))
texts = [''.join(t.text or '' for t in p.iter(qn('w:t'))) for p in ps]
ref_head = next(i for i, t in enumerate(texts) if '参考文献' in t.strip() and len(t.strip()) < 20)
ref_ps = {}
for i in range(ref_head + 1, len(ps)):
    m = re.match(r'^\[(\d+)\]', texts[i].strip())
    if m:
        ref_ps[int(m.group(1))] = i
    elif texts[i].strip() == '':
        continue
    elif ref_ps:
        break
assert sorted(ref_ps) == list(range(1, 17)), ref_ps

# 1) replace body citation runs with internal hyperlinks; add citeN bookmarks at first occurrence
first_seen = {}
hyper_count = 0
for pi in range(ref_head):
    p = ps[pi]
    for run in list(p):
        if run.tag != qn('w:r'):
            continue
        txt = ''.join(t.text or '' for t in run.iter(qn('w:t')))
        m = re.fullmatch(r'\[(\d+)\]', txt)
        if not m:
            continue
        n = int(m.group(1))
        assert 1 <= n <= 16, (pi, n)
        rpr = run.find(qn('w:rPr'))
        h = make_hyperlink(f'ref{n}', rpr, txt)
        pos = list(p).index(run)
        p.remove(run)
        new_elems = [h]
        if n not in first_seen:
            first_seen[n] = pi
            bm_start = make_bm_start(next_id, f'cite{n}')
            next_id += 1
            bm_end = make_bm_end(next_id - 1)
            new_elems = [bm_start, h, bm_end]
        for off, el in enumerate(new_elems):
            p.insert(pos + off, el)
        hyper_count += 1
assert sorted(first_seen) == list(range(1, 17)), first_seen
print('first_seen', first_seen, 'hyperlinks', hyper_count)

# 2) rebuild refN bookmarks around whole reference paragraph and make [n] linker back to citeN
ref_bm_count = 0
for n, idx in ref_ps.items():
    p = ps[idx]
    # remove existing bookmark start/end children in this paragraph
    for ch in list(p):
        if ch.tag in (qn('w:bookmarkStart'), qn('w:bookmarkEnd')):
            p.remove(ch)
    runs = [ch for ch in p if ch.tag == qn('w:r')]
    assert len(runs) == 1, (n, len(runs))
    run = runs[0]
    full = ''.join(t.text or '' for t in run.iter(qn('w:t')))
    prefix = f'[{n}]'
    assert full.startswith(prefix), (n, full[:20])
    rest = full[len(prefix):]
    rpr = run.find(qn('w:rPr'))
    h = make_hyperlink(f'cite{n}', rpr, prefix)
    r2 = make_text_run(rpr, rest)
    pos = list(p).index(run)
    p.remove(run)
    bm_start = make_bm_start(next_id, f'ref{n}')
    bm_end = make_bm_end(next_id)
    next_id += 1
    for off, el in enumerate([bm_start, h, r2, bm_end]):
        p.insert(pos + off, el)
    ref_bm_count += 1
print('ref bookmarks rebuilt', ref_bm_count)

doc.save(SRC)

# verify structure
z = __import__('zipfile').ZipFile(SRC)
xml = z.read('word/document.xml').decode('utf-8')
print('saved', SRC, os.path.getsize(SRC), 'hyperlinks', xml.count('<w:hyperlink'), 'bookmarkStart', xml.count('<w:bookmarkStart'))
print('anchors', sorted(set(re.findall(r'w:anchor="([^"]+)"', xml))))
print('bookmark_names', sorted(set(re.findall(r'w:name="([^"]+)"', xml))))