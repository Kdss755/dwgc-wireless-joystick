import sys, json, zipfile, re
from pathlib import Path
from lxml import etree
sys.stdout.reconfigure(encoding='utf-8')
j=json.loads(Path(r'D:\DWGC\_t\figcheck\canvas_fetch_check_tables.json').read_text(encoding='utf-8'))
SRC=j['data']['document']['content']
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
z=zipfile.ZipFile(SRC); root=etree.fromstring(z.read('word/document.xml')); body=root.find(W+'body')
def ptext(el): return ''.join(t.text or '' for t in el.iter(W+'t'))
def walk(el, out):
    for ch in el:
        tag=etree.QName(ch).localname
        if tag=='tbl': out.append(ch)
        if tag in ('tc','tr','body','txbxContent','sdt','sdtContent','tbl'): walk(ch,out)
tables=[]; walk(body,tables)
print('=== TABLES', len(tables), '===')
for ti,tbl in enumerate(tables):
    trs=tbl.findall(W+'tr')
    ncell=len(trs[0].findall(W+'tc')) if trs else 0
    print(f'\nT{ti}: rows={len(trs)} cols={ncell}')
    if ncell < 2:
        print('  [layout frame, 1 column]')
        continue
    # table borders
    tp=tbl.find(W+'tblPr'); tb=tp.find(W+'tblBorders') if tp is not None else None
    def bd(e):
        if e is None: return None
        return (e.get(W+'val'), e.get(W+'sz'))
    print('  tblBorders:', {etree.QName(e).localname:bd(e) for e in tb} if tb is not None else None)
    # gather tc borders per row / cell
    issues=[]
    for ri,tr in enumerate(trs):
        trPr=tr.find(W+'trPr'); hdr=trPr is not None and trPr.find(W+'tblHeader') is not None; cant=trPr is not None and trPr.find(W+'cantSplit') is not None
        if not cant: issues.append(f'row{ri} no cantSplit')
        if ri==0 and not hdr: issues.append('header no tblHeader')
        for ci,tc in enumerate(tr.findall(W+'tc')):
            tcPr=tc.find(W+'tcPr'); tcb=tcPr.find(W+'tcBorders') if tcPr is not None else None
            if tcb is not None:
                vals={etree.QName(e).localname:(e.get(W+'val'),e.get(W+'sz')) for e in tcb}
                # flag any non-nil side except header bottom
                for side,(val,sz) in vals.items():
                    if val not in (None,'nil','none'):
                        if not (ri==0 and side=='bottom' and val=='single' and sz=='6'):
                            issues.append(f'row{ri} cell{ci} {side}={val}/{sz}')
            # fonts
            for r in tc.iter(W+'r'):
                rPr=r.find(W+'rPr'); rf=rPr.find(W+'rFonts') if rPr is not None else None; sz=rPr.find(W+'sz') if rPr is not None else None
                if r.find(W+'t') is not None and r.find(W+'t').text:
                    if rf is None or any(rf.get(W+a)!='宋体' for a in ('ascii','hAnsi','eastAsia','cs')) or sz is None or sz.get(W+'val')!='21':
                        issues.append(f'row{ri} cell{ci} font={rf.get(W+"eastAsia") if rf is not None else None}/{sz.get(W+"val") if sz is not None else None}')
    # header row bottom border present?
    hdrb=[]
    for tc in trs[0].findall(W+'tc'):
        tcPr=tc.find(W+'tcPr'); tcb=tcPr.find(W+'tcBorders') if tcPr is not None else None
        hdrb.append(tcb is not None and tcb.find(W+'bottom') is not None and tcb.find(W+'bottom').get(W+'val')=='single')
    print('  headerBottomAll:', all(hdrb), 'headerRepeat:', all((tr.find(W+'trPr') is not None and tr.find(W+'trPr').find(W+'tblHeader') is not None) for tr in [trs[0]]), 'allCantSplit:', all(tr.find(W+'trPr') is not None and tr.find(W+'trPr').find(W+'cantSplit') is not None for tr in trs))
    print('  issues:', issues[:12], 'total', len(issues))
    print('  first row:', [ptext(tc).strip()[:20] for tc in trs[0].findall(W+'tc')])

print('\n=== REFERENCES ===')
ps=list(body.iter(W+'p'))
refs=[]
for i,p in enumerate(ps):
    t=ptext(p).strip()
    m=re.match(r'^\[(\d+)\]\s*(.*)$', t)
    if m and len(m.group(2))>20:
        refs.append((int(m.group(1)), t, i))
for n,t,i in refs:
    print(f'P{i} {t}')

print('\n=== CITATIONS IN BODY ORDER ===')
# paragraphs before first reference para
ref_start=min(i for _,_,i in refs) if refs else len(ps)
cite_re=re.compile(r'\[(\d+(?:\s*[-—–,，、]\s*\d+)*)\]')
all_cites=[]
for pi,p in enumerate(ps[:ref_start]):
    t=ptext(p)
    # skip formula? citations in brackets
    for m in cite_re.finditer(t):
        s=m.group(1)
        # expand ranges and commas
        nums=[]
        for part in re.split(r'[,，、]', s):
            part=part.strip()
            rm=re.match(r'^(\d+)\s*[-—–]\s*(\d+)$', part)
            if rm:
                a,b=map(int,rm.groups()); nums.extend(range(a,b+1))
            elif part.isdigit(): nums.append(int(part))
        # capture sentence context around
        start=max(0,m.start()-60); end=min(len(t),m.end()+40)
        ctx=t[start:end]
        all_cites.append((pi, m.start(), s, nums, t, ctx))
# print compact
for pi,pos,s,nums,t,ctx in all_cites:
    print(f'P{pi} [{s}] -> {nums} | ...{ctx}...')
print('total occurrences', len(all_cites))
print('order of first appearance:')
seen=[]
for _,_,_,nums,_,_ in all_cites:
    for n in nums:
        if n not in seen: seen.append(n)
print(seen)
print('ref numbers:', [n for n,_,_ in refs])
print('missing citations:', sorted(set(n for n,_,_ in refs)-set(seen)))
print('cited but no ref:', sorted(set(seen)-set(n for n,_,_ in refs)))
print('first appearance ascending?', seen==sorted(seen))
# detect out of order occurrences relative to first appearance